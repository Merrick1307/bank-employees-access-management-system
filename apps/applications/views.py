"""Applications views."""
from django.db import models
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from apps.core.permissions import HexIAMPermission
from .models import Application, Entitlement, AccessPackage, EmployeeEntitlement
from .serializers import (
    ApplicationListSerializer,
    ApplicationDetailSerializer,
    EntitlementSerializer,
    AccessPackageSerializer,
    EmployeeEntitlementSerializer,
)


class ApplicationViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Application catalog.
    
    Endpoints:
    - GET /applications/ - List all active applications
    - GET /applications/{id}/ - Get application details
    - GET /applications/{id}/entitlements/ - Get application entitlements
    """
    
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["risk_level", "is_sox_relevant", "is_pci_relevant"]
    search_fields = ["name", "code", "description"]
    
    def get_queryset(self):
        return Application.objects.filter(
            status=Application.Status.ACTIVE
        ).select_related("business_owner", "technical_owner")
    
    def get_serializer_class(self):
        if self.action == "list":
            return ApplicationListSerializer
        return ApplicationDetailSerializer
    
    @action(detail=True, methods=["get"])
    def entitlements(self, request, pk=None):
        """Get application entitlements."""
        application = self.get_object()
        entitlements = application.entitlements.filter(
            is_active=True
        ).prefetch_related("conflicts_with")
        
        serializer = EntitlementSerializer(entitlements, many=True)
        return Response(serializer.data)


class EntitlementViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Entitlement catalog.
    
    Endpoints:
    - GET /entitlements/ - List all entitlements
    - GET /entitlements/{id}/ - Get entitlement details
    """
    
    permission_classes = [IsAuthenticated]
    serializer_class = EntitlementSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["application", "is_privileged", "is_sensitive"]
    search_fields = ["name", "code", "description"]
    
    def get_queryset(self):
        return Entitlement.objects.filter(
            is_active=True,
            application__status=Application.Status.ACTIVE
        ).select_related("application").prefetch_related("conflicts_with")


class AccessPackageViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Access packages (bundles of entitlements).
    
    Endpoints:
    - GET /packages/ - List all packages
    - GET /packages/{id}/ - Get package details
    """
    
    permission_classes = [IsAuthenticated]
    serializer_class = AccessPackageSerializer
    
    def get_queryset(self):
        return AccessPackage.objects.filter(
            is_active=True
        ).select_related("owner").prefetch_related("entitlements")
    
    @action(detail=False, methods=["get"])
    def recommended(self, request):
        """Get packages recommended for current user."""
        user = request.user
        
        # Get packages recommended for user's role or department
        packages = AccessPackage.objects.filter(
            is_active=True
        ).filter(
            models.Q(recommended_for_roles__contains=[user.role]) |
            models.Q(recommended_for_departments=user.department)
        ).distinct()
        
        serializer = self.get_serializer(packages, many=True)
        return Response(serializer.data)


class MyAccessViewSet(viewsets.ViewSet):
    """
    Current user's access.
    
    Endpoints:
    - GET /my-access/ - List my current entitlements
    - GET /my-access/by-application/ - Group by application
    """
    
    permission_classes = [IsAuthenticated]
    
    def list(self, request):
        """List all my entitlements."""
        entitlements = EmployeeEntitlement.objects.filter(
            employee=request.user,
            is_active=True
        ).select_related(
            "entitlement", "entitlement__application", "granted_by"
        ).order_by("entitlement__application__name")
        
        serializer = EmployeeEntitlementSerializer(entitlements, many=True)
        return Response({
            "count": entitlements.count(),
            "entitlements": serializer.data
        })
    
    @action(detail=False, methods=["get"])
    def by_application(self, request):
        """Group entitlements by application."""
        entitlements = EmployeeEntitlement.objects.filter(
            employee=request.user,
            is_active=True
        ).select_related(
            "entitlement", "entitlement__application"
        ).order_by("entitlement__application__name")
        
        # Group by application
        by_app = {}
        for ent in entitlements:
            app_code = ent.entitlement.application.code
            if app_code not in by_app:
                by_app[app_code] = {
                    "application": ApplicationListSerializer(
                        ent.entitlement.application
                    ).data,
                    "entitlements": []
                }
            by_app[app_code]["entitlements"].append(
                EmployeeEntitlementSerializer(ent).data
            )
        
        return Response(list(by_app.values()))
    
    @action(detail=False, methods=["get"])
    def expiring_soon(self, request):
        """Get entitlements expiring within 7 days."""
        from django.utils import timezone
        from datetime import timedelta
        
        threshold = timezone.now() + timedelta(days=7)
        
        entitlements = EmployeeEntitlement.objects.filter(
            employee=request.user,
            is_active=True,
            expires_at__lte=threshold,
            expires_at__gt=timezone.now()
        ).select_related("entitlement", "entitlement__application")
        
        serializer = EmployeeEntitlementSerializer(entitlements, many=True)
        return Response(serializer.data)
