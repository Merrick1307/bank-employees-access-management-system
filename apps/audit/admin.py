"""Audit admin configuration."""
from django.contrib import admin

from .models import AuditLog, AuditLogArchive


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = [
        "timestamp", "event_type", "severity", "actor_email",
        "target_type", "target_name", "ip_address"
    ]
    list_filter = ["event_type", "severity", "timestamp"]
    search_fields = [
        "actor_email", "actor_id", "target_id", "target_name",
        "message", "ip_address"
    ]
    readonly_fields = [
        "id", "event_type", "severity", "message",
        "actor_id", "actor_email", "actor_name", "actor_role",
        "target_type", "target_id", "target_name",
        "tenant_id", "ip_address", "user_agent", "request_id", "session_id",
        "access_request_id", "application_id", "entitlement_id",
        "old_value", "new_value", "metadata", "timestamp"
    ]
    date_hierarchy = "timestamp"
    ordering = ["-timestamp"]
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AuditLogArchive)
class AuditLogArchiveAdmin(admin.ModelAdmin):
    list_display = ["year", "month", "record_count", "archive_date", "created_at"]
    list_filter = ["year"]
    readonly_fields = ["archive_date", "record_count", "checksum", "created_at"]
    ordering = ["-year", "-month"]
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
