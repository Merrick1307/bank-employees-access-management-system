"""Access Request views."""
from django.db.models import Q
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.core.permissions import HexIAMPermission, CanApproveAccessRequests
from apps.audit.models import AuditLog
from .models import AccessRequest, ApprovalStep
from .serializers import (
    AccessRequestListSerializer,
    AccessRequestDetailSerializer,
    AccessRequestCreateSerializer,
    ApprovalActionSerializer,
    RejectActionSerializer,
    DelegateActionSerializer,
)
from .services import AccessRequestService


class AccessRequestViewSet(viewsets.ModelViewSet):
    """
    Access Request management.
    
    Endpoints:
    - GET /access-requests/ - List my requests
    - POST /access-requests/ - Create new request
    - GET /access-requests/{id}/ - Get request details
    - POST /access-requests/{id}/submit/ - Submit for approval
    - POST /access-requests/{id}/cancel/ - Cancel request
    - GET /access-requests/pending-approvals/ - My pending approvals
    - POST /access-requests/{id}/approve/ - Approve request
    - POST /access-requests/{id}/reject/ - Reject request
    """
    
    permission_classes = [IsAuthenticated]
    hex_resource = "access_requests"
    
    def get_queryset(self):
        user = self.request.user
        
        # Base queryset with related data
        qs = AccessRequest.objects.select_related(
            "requester", "on_behalf_of", "application"
        ).prefetch_related("entitlements", "approval_steps")
        
        # Filter based on action
        if self.action == "pending_approvals":
            # Requests where user is assigned approver
            return qs.filter(
                approval_steps__assigned_to=user,
                approval_steps__status=ApprovalStep.Status.PENDING,
                status__in=[AccessRequest.Status.PENDING, AccessRequest.Status.IN_REVIEW]
            ).distinct()
        
        # Default: user's own requests or requests on their behalf
        return qs.filter(
            Q(requester=user) | Q(on_behalf_of=user)
        ).order_by("-created_at")
    
    def get_serializer_class(self):
        if self.action == "list":
            return AccessRequestListSerializer
        if self.action == "create":
            return AccessRequestCreateSerializer
        return AccessRequestDetailSerializer
    
    def perform_create(self, serializer):
        access_request = serializer.save()
        
        AuditLog.log(
            AuditLog.EventType.REQUEST_CREATED,
            f"Access request {access_request.request_number} created",
            actor=self.request.user,
            target=access_request,
            request=self.request,
            access_request_id=access_request.id
        )
    
    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        """Submit request for approval."""
        access_request = self.get_object()
        
        if access_request.status != AccessRequest.Status.DRAFT:
            return Response(
                {"error": "Only draft requests can be submitted"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            service = AccessRequestService()
            service.submit_request(access_request, request.user)
            
            AuditLog.log(
                AuditLog.EventType.REQUEST_SUBMITTED,
                f"Access request {access_request.request_number} submitted",
                actor=request.user,
                target=access_request,
                request=request,
                access_request_id=access_request.id
            )
            
            return Response(
                AccessRequestDetailSerializer(access_request).data
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """Cancel request."""
        access_request = self.get_object()
        
        if access_request.status in [
            AccessRequest.Status.PROVISIONED,
            AccessRequest.Status.FAILED
        ]:
            return Response(
                {"error": "Cannot cancel completed requests"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        reason = request.data.get("reason", "")
        access_request.cancel(reason)
        
        AuditLog.log(
            AuditLog.EventType.REQUEST_CANCELLED,
            f"Access request {access_request.request_number} cancelled",
            actor=request.user,
            target=access_request,
            request=request,
            access_request_id=access_request.id
        )
        
        return Response({"message": "Request cancelled"})
    
    @action(detail=False, methods=["get"])
    def pending_approvals(self, request):
        """List requests pending my approval."""
        qs = self.get_queryset()
        serializer = AccessRequestListSerializer(qs, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=["post"], permission_classes=[CanApproveAccessRequests])
    def approve(self, request, pk=None):
        """Approve request."""
        access_request = self.get_object()
        serializer = ApprovalActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            service = AccessRequestService()
            service.approve_request(
                access_request,
                request.user,
                serializer.validated_data.get("comments", "")
            )
            
            AuditLog.log(
                AuditLog.EventType.REQUEST_APPROVED,
                f"Access request {access_request.request_number} approved",
                actor=request.user,
                target=access_request,
                request=request,
                access_request_id=access_request.id
            )
            
            return Response(
                AccessRequestDetailSerializer(access_request).data
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=["post"], permission_classes=[CanApproveAccessRequests])
    def reject(self, request, pk=None):
        """Reject request."""
        access_request = self.get_object()
        serializer = RejectActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            service = AccessRequestService()
            service.reject_request(
                access_request,
                request.user,
                serializer.validated_data["comments"]
            )
            
            AuditLog.log(
                AuditLog.EventType.REQUEST_REJECTED,
                f"Access request {access_request.request_number} rejected",
                actor=request.user,
                target=access_request,
                request=request,
                access_request_id=access_request.id
            )
            
            return Response({"message": "Request rejected"})
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=["post"], permission_classes=[CanApproveAccessRequests])
    def delegate(self, request, pk=None):
        """Delegate approval to another user."""
        access_request = self.get_object()
        serializer = DelegateActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        from apps.employees.models import Employee
        try:
            delegate_to = Employee.objects.get(
                id=serializer.validated_data["delegate_to_id"]
            )
        except Employee.DoesNotExist:
            return Response(
                {"error": "Delegate user not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Find current user's pending step
        step = access_request.approval_steps.filter(
            assigned_to=request.user,
            status=ApprovalStep.Status.PENDING
        ).first()
        
        if not step:
            return Response(
                {"error": "No pending approval step found for you"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        step.delegate(request.user, delegate_to)
        
        AuditLog.log(
            AuditLog.EventType.REQUEST_APPROVED,
            f"Approval delegated to {delegate_to.email}",
            actor=request.user,
            target=access_request,
            request=request,
            access_request_id=access_request.id,
            metadata={"delegated_to": delegate_to.email}
        )
        
        return Response({"message": f"Delegated to {delegate_to.email}"})
