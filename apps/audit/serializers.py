"""Audit serializers."""
from rest_framework import serializers

from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    """Audit log entry."""
    event_type_display = serializers.CharField(source="get_event_type_display", read_only=True)
    severity_display = serializers.CharField(source="get_severity_display", read_only=True)
    
    class Meta:
        model = AuditLog
        fields = [
            "id", "event_type", "event_type_display",
            "severity", "severity_display", "message",
            "actor_id", "actor_email", "actor_name",
            "target_type", "target_id", "target_name",
            "ip_address", "user_agent",
            "access_request_id", "application_id",
            "metadata", "timestamp"
        ]


class AuditLogFilterSerializer(serializers.Serializer):
    """Filter options for audit logs."""
    event_type = serializers.ChoiceField(
        choices=AuditLog.EventType.choices,
        required=False
    )
    severity = serializers.ChoiceField(
        choices=AuditLog.Severity.choices,
        required=False
    )
    actor_email = serializers.EmailField(required=False)
    date_from = serializers.DateTimeField(required=False)
    date_to = serializers.DateTimeField(required=False)
