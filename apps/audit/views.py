"""Audit views."""
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from apps.core.permissions import IsComplianceOfficer
from .models import AuditLog
from .serializers import AuditLogSerializer


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Audit logs (read-only).
    
    Endpoints:
    - GET /audit/logs/ - List audit logs
    - GET /audit/logs/{id}/ - Log entry details
    - GET /audit/logs/by-user/{user_id}/ - Logs for specific user
    - GET /audit/logs/by-request/{request_id}/ - Logs for access request
    """
    
    permission_classes = [IsAuthenticated, IsComplianceOfficer]
    serializer_class = AuditLogSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["event_type", "severity", "actor_email"]
    
    def get_queryset(self):
        qs = AuditLog.objects.all().order_by("-timestamp")
        
        # Date filters
        date_from = self.request.query_params.get("date_from")
        date_to = self.request.query_params.get("date_to")
        
        if date_from:
            qs = qs.filter(timestamp__gte=date_from)
        if date_to:
            qs = qs.filter(timestamp__lte=date_to)
        
        return qs
    
    @action(detail=False, methods=["get"], url_path="by-user/(?P<user_id>[^/.]+)")
    def by_user(self, request, user_id=None):
        """Get audit logs for a specific user."""
        logs = self.get_queryset().filter(actor_id=user_id)[:100]
        serializer = self.get_serializer(logs, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=["get"], url_path="by-request/(?P<request_id>[^/.]+)")
    def by_request(self, request, request_id=None):
        """Get audit logs for a specific access request."""
        logs = self.get_queryset().filter(access_request_id=request_id)
        serializer = self.get_serializer(logs, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=["get"])
    def recent_errors(self, request):
        """Get recent error logs."""
        logs = self.get_queryset().filter(
            severity__in=[AuditLog.Severity.ERROR, AuditLog.Severity.CRITICAL]
        )[:50]
        serializer = self.get_serializer(logs, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=["get"])
    def security_events(self, request):
        """Get security-related events."""
        security_events = [
            AuditLog.EventType.LOGIN_FAILED,
            AuditLog.EventType.EMERGENCY_ACCESS,
            AuditLog.EventType.BREAK_GLASS,
            AuditLog.EventType.SOD_VIOLATION_DETECTED,
            AuditLog.EventType.ACCESS_REVOKED,
        ]
        logs = self.get_queryset().filter(event_type__in=security_events)[:100]
        serializer = self.get_serializer(logs, many=True)
        return Response(serializer.data)
