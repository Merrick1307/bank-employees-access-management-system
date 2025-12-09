"""Certifications views."""
from django.db.models import Q
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.core.permissions import CanCertifyAccess
from apps.audit.models import AuditLog
from .models import CertificationCampaign, CertificationItem
from .serializers import (
    CertificationCampaignListSerializer,
    CertificationCampaignDetailSerializer,
    CertificationItemSerializer,
    CertifyActionSerializer,
    RevokeActionSerializer,
    BulkCertifySerializer,
)


class CertificationCampaignViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Certification campaigns.
    
    Endpoints:
    - GET /certifications/campaigns/ - List campaigns
    - GET /certifications/campaigns/{id}/ - Campaign details
    - GET /certifications/campaigns/{id}/items/ - Campaign items
    """
    
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return CertificationCampaign.objects.filter(
            status__in=[
                CertificationCampaign.Status.ACTIVE,
                CertificationCampaign.Status.IN_PROGRESS,
                CertificationCampaign.Status.COMPLETED
            ]
        ).prefetch_related("certification_items")
    
    def get_serializer_class(self):
        if self.action == "list":
            return CertificationCampaignListSerializer
        return CertificationCampaignDetailSerializer
    
    @action(detail=True, methods=["get"])
    def items(self, request, pk=None):
        """Get campaign items assigned to current user."""
        campaign = self.get_object()
        
        items = campaign.certification_items.filter(
            reviewer=request.user
        ).select_related(
            "employee", "employee_entitlement", "employee_entitlement__entitlement"
        )
        
        serializer = CertificationItemSerializer(items, many=True)
        return Response(serializer.data)


class CertificationItemViewSet(viewsets.ModelViewSet):
    """
    Certification items (individual access reviews).
    
    Endpoints:
    - GET /certifications/items/ - List my pending items
    - GET /certifications/items/{id}/ - Item details
    - POST /certifications/items/{id}/certify/ - Certify access
    - POST /certifications/items/{id}/revoke/ - Revoke access
    - POST /certifications/items/bulk-certify/ - Bulk certify
    """
    
    permission_classes = [IsAuthenticated, CanCertifyAccess]
    serializer_class = CertificationItemSerializer
    
    def get_queryset(self):
        user = self.request.user
        
        return CertificationItem.objects.filter(
            Q(reviewer=user) | Q(delegated_to=user),
            campaign__status__in=[
                CertificationCampaign.Status.ACTIVE,
                CertificationCampaign.Status.IN_PROGRESS
            ]
        ).select_related(
            "campaign", "employee", "reviewer",
            "employee_entitlement", "employee_entitlement__entitlement"
        )
    
    @action(detail=False, methods=["get"])
    def pending(self, request):
        """Get only pending items."""
        items = self.get_queryset().filter(
            status=CertificationItem.Status.PENDING
        )
        serializer = self.get_serializer(items, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=["post"])
    def certify(self, request, pk=None):
        """Certify this access."""
        item = self.get_object()
        serializer = CertifyActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        if item.status != CertificationItem.Status.PENDING:
            return Response(
                {"error": "Item already processed"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        item.certify(
            request.user,
            serializer.validated_data.get("justification", "")
        )
        
        AuditLog.log(
            AuditLog.EventType.ACCESS_CERTIFIED,
            f"Access certified: {item.employee_entitlement}",
            actor=request.user,
            target=item.employee_entitlement,
            request=request
        )
        
        return Response(CertificationItemSerializer(item).data)
    
    @action(detail=True, methods=["post"])
    def revoke(self, request, pk=None):
        """Revoke this access."""
        item = self.get_object()
        serializer = RevokeActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        if item.status != CertificationItem.Status.PENDING:
            return Response(
                {"error": "Item already processed"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        item.revoke(
            request.user,
            serializer.validated_data["justification"]
        )
        
        # Trigger deprovisioning
        from apps.access_requests.tasks import get_service_account_token
        from apps.access_requests.services import ProvisioningService
        
        try:
            admin_token = get_service_account_token()
            service = ProvisioningService()
            service.deprovision(
                item.employee,
                item.employee_entitlement.entitlement,
                admin_token,
                reason="certification_revoked"
            )
        except Exception as e:
            # Log but don't fail the certification
            AuditLog.log(
                AuditLog.EventType.PROVISIONING_FAILED,
                f"Failed to deprovision after certification revoke: {e}",
                severity="error"
            )
        
        AuditLog.log(
            AuditLog.EventType.ACCESS_DECERTIFIED,
            f"Access decertified: {item.employee_entitlement}",
            actor=request.user,
            target=item.employee_entitlement,
            request=request
        )
        
        return Response({"message": "Access revoked"})
    
    @action(detail=False, methods=["post"])
    def bulk_certify(self, request):
        """Bulk certify multiple items."""
        serializer = BulkCertifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        item_ids = serializer.validated_data["item_ids"]
        justification = serializer.validated_data.get("justification", "")
        
        items = self.get_queryset().filter(
            id__in=item_ids,
            status=CertificationItem.Status.PENDING
        )
        
        certified_count = 0
        for item in items:
            item.certify(request.user, justification)
            certified_count += 1
            
            AuditLog.log(
                AuditLog.EventType.ACCESS_CERTIFIED,
                f"Access certified (bulk): {item.employee_entitlement}",
                actor=request.user,
                target=item.employee_entitlement
            )
        
        return Response({
            "message": f"Certified {certified_count} items",
            "certified_count": certified_count
        })
    
    @action(detail=True, methods=["post"])
    def delegate(self, request, pk=None):
        """Delegate certification to another reviewer."""
        item = self.get_object()
        delegate_to_id = request.data.get("delegate_to_id")
        
        if not delegate_to_id:
            return Response(
                {"error": "delegate_to_id required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from apps.employees.models import Employee
        try:
            delegate_to = Employee.objects.get(id=delegate_to_id)
        except Employee.DoesNotExist:
            return Response(
                {"error": "Delegate user not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        item.delegate(request.user, delegate_to)
        
        return Response({"message": f"Delegated to {delegate_to.email}"})
