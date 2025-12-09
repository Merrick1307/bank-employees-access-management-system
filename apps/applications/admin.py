"""Applications admin configuration."""
from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import Application, Entitlement, AccessPackage, EmployeeEntitlement


class EntitlementInline(admin.TabularInline):
    model = Entitlement
    extra = 0
    show_change_link = True


@admin.register(Application)
class ApplicationAdmin(SimpleHistoryAdmin):
    list_display = [
        "code", "name", "risk_level", "status",
        "business_owner", "is_sox_relevant", "is_pci_relevant"
    ]
    list_filter = ["status", "risk_level", "is_sox_relevant", "is_pci_relevant"]
    search_fields = ["code", "name", "description"]
    autocomplete_fields = ["business_owner", "technical_owner"]
    
    inlines = [EntitlementInline]
    
    fieldsets = (
        ("Basic Info", {
            "fields": ("name", "code", "description", "hex_resource_prefix")
        }),
        ("Classification", {
            "fields": ("risk_level", "status")
        }),
        ("Ownership", {
            "fields": ("business_owner", "technical_owner")
        }),
        ("Compliance", {
            "fields": (
                "is_sox_relevant", "is_pci_relevant", "is_glba_relevant",
                "data_classification"
            )
        }),
        ("Approval Workflow", {
            "fields": (
                "requires_manager_approval", "requires_owner_approval",
                "requires_security_approval", "auto_approve_for_roles"
            )
        }),
        ("Certification", {
            "fields": ("certification_frequency_days", "last_certification_date")
        }),
        ("Integration", {
            "fields": ("provisioning_method", "provisioning_config"),
            "classes": ("collapse",)
        }),
        ("Links", {
            "fields": ("url", "documentation_url", "support_contact"),
            "classes": ("collapse",)
        }),
    )


@admin.register(Entitlement)
class EntitlementAdmin(SimpleHistoryAdmin):
    list_display = [
        "code", "name", "application", "entitlement_type",
        "is_privileged", "is_sensitive", "is_active"
    ]
    list_filter = ["application", "entitlement_type", "is_privileged", "is_sensitive", "is_active"]
    search_fields = ["code", "name", "description", "hex_resource"]
    autocomplete_fields = ["application"]
    filter_horizontal = ["conflicts_with", "additional_approvers"]
    
    fieldsets = (
        ("Basic Info", {
            "fields": ("application", "name", "code", "description", "entitlement_type")
        }),
        ("HEX IAM Mapping", {
            "fields": ("hex_resource", "hex_actions", "hex_conditions", "hex_policy_template")
        }),
        ("Risk", {
            "fields": ("is_privileged", "is_sensitive", "risk_score")
        }),
        ("SoD", {
            "fields": ("conflicts_with",)
        }),
        ("Approval", {
            "fields": ("requires_additional_approval", "additional_approvers")
        }),
        ("Status", {
            "fields": ("is_active",)
        }),
    )


@admin.register(AccessPackage)
class AccessPackageAdmin(SimpleHistoryAdmin):
    list_display = ["code", "name", "owner", "total_entitlements", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["code", "name", "description"]
    autocomplete_fields = ["owner"]
    filter_horizontal = ["entitlements", "recommended_for_departments"]


@admin.register(EmployeeEntitlement)
class EmployeeEntitlementAdmin(SimpleHistoryAdmin):
    list_display = [
        "employee", "entitlement", "source", "granted_at",
        "expires_at", "last_certified_at", "is_active"
    ]
    list_filter = ["source", "is_active", "entitlement__application"]
    search_fields = ["employee__email", "entitlement__code", "hex_policy_id"]
    autocomplete_fields = ["employee", "entitlement", "access_request", "granted_by"]
    readonly_fields = ["last_certified_at", "last_certified_by"]
