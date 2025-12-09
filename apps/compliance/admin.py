"""Compliance admin configuration."""
from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import SoDRule, SoDViolation, ComplianceReport


@admin.register(SoDRule)
class SoDRuleAdmin(SimpleHistoryAdmin):
    list_display = [
        "code", "name", "rule_type", "severity", "status",
        "block_request", "require_approval"
    ]
    list_filter = ["status", "severity", "rule_type", "block_request"]
    search_fields = ["code", "name", "description"]
    autocomplete_fields = ["owner"]
    filter_horizontal = [
        "side_a_entitlements", "side_a_applications",
        "side_b_entitlements", "side_b_applications"
    ]
    
    fieldsets = (
        ("Rule Info", {
            "fields": ("name", "code", "description", "rule_type", "severity", "status")
        }),
        ("Side A (Conflict Source)", {
            "fields": (
                "side_a_description",
                "side_a_entitlements", "side_a_applications", "side_a_roles"
            )
        }),
        ("Side B (Conflict Target)", {
            "fields": (
                "side_b_description",
                "side_b_entitlements", "side_b_applications", "side_b_roles"
            )
        }),
        ("Compliance", {
            "fields": ("regulatory_reference", "control_id")
        }),
        ("Actions", {
            "fields": (
                "block_request", "require_approval",
                "notify_on_violation", "notification_emails"
            )
        }),
        ("Ownership", {
            "fields": ("owner",)
        }),
    )


@admin.register(SoDViolation)
class SoDViolationAdmin(SimpleHistoryAdmin):
    list_display = [
        "rule", "employee", "status", "detected_at",
        "risk_accepted", "remediated_at"
    ]
    list_filter = ["status", "rule__severity", "risk_accepted"]
    search_fields = ["employee__email", "rule__name", "rule__code"]
    autocomplete_fields = [
        "rule", "employee", "access_request",
        "risk_accepted_by", "remediated_by"
    ]
    filter_horizontal = ["side_a_entitlements", "side_b_entitlements"]
    readonly_fields = ["detected_at", "detected_by"]
    date_hierarchy = "detected_at"
    
    fieldsets = (
        ("Violation Info", {
            "fields": ("rule", "employee", "status", "detected_at", "detected_by")
        }),
        ("Violating Access", {
            "fields": ("side_a_entitlements", "side_b_entitlements")
        }),
        ("Related Request", {
            "fields": ("access_request",)
        }),
        ("Risk Acceptance", {
            "fields": (
                "risk_accepted", "risk_accepted_by", "risk_accepted_at",
                "risk_acceptance_justification", "risk_acceptance_expires"
            )
        }),
        ("Remediation", {
            "fields": (
                "remediation_plan", "remediation_due_date",
                "remediated_at", "remediated_by"
            )
        }),
        ("Notes", {
            "fields": ("notes",)
        }),
    )


@admin.register(ComplianceReport)
class ComplianceReportAdmin(admin.ModelAdmin):
    list_display = ["name", "report_type", "generated_at", "generated_by"]
    list_filter = ["report_type"]
    search_fields = ["name"]
    autocomplete_fields = ["generated_by"]
    filter_horizontal = ["applications", "departments"]
    readonly_fields = ["generated_at", "report_data"]
    date_hierarchy = "generated_at"
