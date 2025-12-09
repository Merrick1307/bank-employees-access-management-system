"""Access Requests admin configuration."""
from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import AccessRequest, ApprovalStep, ProvisioningRecord


class ApprovalStepInline(admin.TabularInline):
    model = ApprovalStep
    extra = 0
    readonly_fields = ["decision_by", "decision_at"]
    autocomplete_fields = ["assigned_to", "assigned_group"]


class ProvisioningRecordInline(admin.TabularInline):
    model = ProvisioningRecord
    extra = 0
    readonly_fields = ["executed_at", "executed_by", "hex_response"]


@admin.register(AccessRequest)
class AccessRequestAdmin(SimpleHistoryAdmin):
    list_display = [
        "request_number", "requester", "application", "request_type",
        "status", "priority", "created_at"
    ]
    list_filter = ["status", "request_type", "priority", "application"]
    search_fields = ["request_number", "requester__email", "business_justification"]
    autocomplete_fields = ["requester", "on_behalf_of", "application"]
    filter_horizontal = ["entitlements"]
    readonly_fields = [
        "request_number", "submitted_at", "approved_at", 
        "provisioned_at", "risk_score", "sod_violations"
    ]
    date_hierarchy = "created_at"
    
    inlines = [ApprovalStepInline, ProvisioningRecordInline]
    
    fieldsets = (
        ("Request Info", {
            "fields": (
                "request_number", "request_type", "status", "priority"
            )
        }),
        ("Requester", {
            "fields": ("requester", "on_behalf_of")
        }),
        ("Access Details", {
            "fields": (
                "application", "entitlements", "requested_resource",
                "requested_actions", "requested_conditions"
            )
        }),
        ("Business Justification", {
            "fields": ("business_justification", "project_code")
        }),
        ("Timeline", {
            "fields": (
                "requested_start_date", "requested_end_date",
                "submitted_at", "approved_at", "provisioned_at", "expires_at"
            )
        }),
        ("Risk Assessment", {
            "fields": ("risk_score", "sod_violations", "requires_risk_acceptance"),
            "classes": ("collapse",)
        }),
        ("Notes", {
            "fields": ("notes",),
            "classes": ("collapse",)
        }),
    )


@admin.register(ApprovalStep)
class ApprovalStepAdmin(SimpleHistoryAdmin):
    list_display = [
        "access_request", "step_type", "step_order", "status",
        "assigned_to", "decision_by", "decision_at"
    ]
    list_filter = ["status", "step_type"]
    search_fields = ["access_request__request_number"]
    autocomplete_fields = ["access_request", "assigned_to", "assigned_group", "decision_by"]


@admin.register(ProvisioningRecord)
class ProvisioningRecordAdmin(SimpleHistoryAdmin):
    list_display = [
        "employee", "application", "action", "status",
        "hex_policy_id", "executed_at"
    ]
    list_filter = ["status", "action", "application"]
    search_fields = ["employee__email", "hex_policy_id"]
    autocomplete_fields = ["employee", "application", "access_request"]
    readonly_fields = ["hex_response", "error_message"]
