"""
Audit models for BEAMS.

Comprehensive audit logging for compliance and security.
"""
import uuid
from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """
    Audit log entry for all access-related events.
    
    Immutable record for compliance requirements.
    """
    
    class EventType(models.TextChoices):
        # Authentication
        LOGIN = "login", "Login"
        LOGOUT = "logout", "Logout"
        LOGIN_FAILED = "login_failed", "Login Failed"
        SESSION_EXPIRED = "session_expired", "Session Expired"
        
        # Access Requests
        REQUEST_CREATED = "request_created", "Request Created"
        REQUEST_SUBMITTED = "request_submitted", "Request Submitted"
        REQUEST_APPROVED = "request_approved", "Request Approved"
        REQUEST_REJECTED = "request_rejected", "Request Rejected"
        REQUEST_CANCELLED = "request_cancelled", "Request Cancelled"
        
        # Provisioning
        ACCESS_GRANTED = "access_granted", "Access Granted"
        ACCESS_REVOKED = "access_revoked", "Access Revoked"
        ACCESS_MODIFIED = "access_modified", "Access Modified"
        PROVISIONING_FAILED = "provisioning_failed", "Provisioning Failed"
        
        # Certification
        CERTIFICATION_STARTED = "cert_started", "Certification Started"
        CERTIFICATION_COMPLETED = "cert_completed", "Certification Completed"
        ACCESS_CERTIFIED = "access_certified", "Access Certified"
        ACCESS_DECERTIFIED = "access_decertified", "Access Decertified"
        
        # Compliance
        SOD_VIOLATION_DETECTED = "sod_detected", "SoD Violation Detected"
        SOD_RISK_ACCEPTED = "sod_accepted", "SoD Risk Accepted"
        SOD_REMEDIATED = "sod_remediated", "SoD Remediated"
        
        # Administration
        CONFIG_CHANGED = "config_changed", "Configuration Changed"
        POLICY_CREATED = "policy_created", "Policy Created"
        POLICY_MODIFIED = "policy_modified", "Policy Modified"
        POLICY_DELETED = "policy_deleted", "Policy Deleted"
        
        # Emergency
        EMERGENCY_ACCESS = "emergency_access", "Emergency Access"
        BREAK_GLASS = "break_glass", "Break Glass Access"
    
    class Severity(models.TextChoices):
        DEBUG = "debug", "Debug"
        INFO = "info", "Info"
        WARNING = "warning", "Warning"
        ERROR = "error", "Error"
        CRITICAL = "critical", "Critical"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Event details
    event_type = models.CharField(max_length=30, choices=EventType.choices)
    severity = models.CharField(
        max_length=10,
        choices=Severity.choices,
        default=Severity.INFO
    )
    message = models.TextField()
    
    # Actor
    actor_id = models.CharField(max_length=50, blank=True)
    actor_email = models.CharField(max_length=255, blank=True)
    actor_name = models.CharField(max_length=200, blank=True)
    actor_role = models.CharField(max_length=100, blank=True)
    
    # Target
    target_type = models.CharField(max_length=50, blank=True)
    target_id = models.CharField(max_length=50, blank=True)
    target_name = models.CharField(max_length=200, blank=True)
    
    # Context
    tenant_id = models.CharField(max_length=50, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    request_id = models.CharField(max_length=100, blank=True, default="")
    session_id = models.CharField(max_length=100, blank=True, default="")
    
    # Related objects
    access_request_id = models.UUIDField(null=True, blank=True, db_index=True)
    application_id = models.UUIDField(null=True, blank=True, db_index=True)
    entitlement_id = models.UUIDField(null=True, blank=True)
    
    # Additional data
    old_value = models.JSONField(null=True, blank=True)
    new_value = models.JSONField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    
    # Timestamp
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        verbose_name = "Audit Log"
        verbose_name_plural = "Audit Logs"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["event_type", "timestamp"]),
            models.Index(fields=["actor_id", "timestamp"]),
            models.Index(fields=["target_type", "target_id"]),
            models.Index(fields=["tenant_id", "timestamp"]),
        ]
    
    def __str__(self):
        return f"{self.timestamp} - {self.event_type} - {self.actor_email or 'system'}"
    
    @classmethod
    def log(
        cls,
        event_type: str,
        message: str,
        actor=None,
        target=None,
        severity: str = "info",
        tenant_id: str = None,
        request=None,
        **kwargs
    ):
        """
        Create an audit log entry.
        
        Usage:
            AuditLog.log(
                AuditLog.EventType.ACCESS_GRANTED,
                "Access granted to loan system",
                actor=employee,
                target=entitlement,
                access_request_id=request.id
            )
        """
        entry = cls(
            event_type=event_type,
            message=message,
            severity=severity,
            tenant_id=tenant_id or "",
        )
        
        # Actor info
        if actor:
            if hasattr(actor, "hex_user_id"):
                entry.actor_id = actor.hex_user_id
                entry.actor_email = actor.email
                entry.actor_name = actor.full_name if hasattr(actor, "full_name") else str(actor)
                entry.actor_role = getattr(actor, "role", "")
            elif hasattr(actor, "email"):
                entry.actor_email = actor.email
        
        # Target info
        if target:
            entry.target_type = target.__class__.__name__
            entry.target_id = str(target.pk)
            entry.target_name = str(target)
        
        # Request info
        if request:
            entry.ip_address = cls._get_client_ip(request)
            entry.user_agent = request.META.get("HTTP_USER_AGENT", "")[:500]
            entry.request_id = request.META.get("HTTP_X_REQUEST_ID", "") or ""
            # Session might not exist with JWT auth
            if hasattr(request, "session") and request.session.session_key:
                entry.session_id = request.session.session_key
            else:
                entry.session_id = ""
            
            if not tenant_id and hasattr(request, "hex_token_data"):
                entry.tenant_id = request.hex_token_data.tenant_id
        
        # Additional fields
        for key, value in kwargs.items():
            if hasattr(entry, key):
                setattr(entry, key, value)
            else:
                entry.metadata[key] = value
        
        entry.save()
        return entry
    
    @staticmethod
    def _get_client_ip(request) -> str:
        """Extract client IP from request."""
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            return x_forwarded_for.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "")


class AuditLogArchive(models.Model):
    """
    Archived audit logs for long-term retention.
    
    Logs older than X months are moved here for compliance.
    """
    
    archive_date = models.DateField()
    month = models.PositiveIntegerField()
    year = models.PositiveIntegerField()
    
    record_count = models.PositiveIntegerField()
    file = models.FileField(upload_to="audit_archives/%Y/")
    checksum = models.CharField(max_length=64)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Audit Log Archive"
        verbose_name_plural = "Audit Log Archives"
        ordering = ["-year", "-month"]
        unique_together = ["month", "year"]
    
    def __str__(self):
        return f"Audit Archive {self.year}-{self.month:02d}"
