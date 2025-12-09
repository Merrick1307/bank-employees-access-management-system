"""Certifications admin configuration."""
from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import CertificationCampaign, CertificationItem


class CertificationItemInline(admin.TabularInline):
    model = CertificationItem
    extra = 0
    readonly_fields = ["decision_by", "decision_at"]
    autocomplete_fields = ["employee", "reviewer"]
    show_change_link = True


@admin.register(CertificationCampaign)
class CertificationCampaignAdmin(SimpleHistoryAdmin):
    list_display = [
        "name", "campaign_type", "status", "scheduled_start",
        "scheduled_end", "completion_rate_display", "created_by"
    ]
    list_filter = ["status", "campaign_type"]
    search_fields = ["name", "description"]
    autocomplete_fields = ["created_by"]
    filter_horizontal = ["applications", "departments"]
    date_hierarchy = "scheduled_start"
    
    inlines = [CertificationItemInline]
    
    fieldsets = (
        ("Campaign Info", {
            "fields": ("name", "description", "campaign_type", "status")
        }),
        ("Scope", {
            "fields": ("applications", "departments", "include_privileged_only")
        }),
        ("Timeline", {
            "fields": (
                "scheduled_start", "scheduled_end",
                "actual_start", "actual_end"
            )
        }),
        ("Notifications", {
            "fields": ("reminder_days", "escalation_enabled", "escalation_after_days")
        }),
        ("Actions", {
            "fields": ("auto_revoke_uncertified",)
        }),
        ("Ownership", {
            "fields": ("created_by",)
        }),
    )
    
    def completion_rate_display(self, obj):
        return f"{obj.completion_rate:.1f}%"
    completion_rate_display.short_description = "Completion"


@admin.register(CertificationItem)
class CertificationItemAdmin(SimpleHistoryAdmin):
    list_display = [
        "campaign", "employee", "reviewer", "status",
        "decision_by", "decision_at"
    ]
    list_filter = ["status", "campaign"]
    search_fields = ["employee__email", "campaign__name"]
    autocomplete_fields = [
        "campaign", "employee", "employee_entitlement",
        "reviewer", "decision_by", "delegated_to", "escalated_to"
    ]
    readonly_fields = ["risk_score_at_review", "sod_violations_at_review"]
