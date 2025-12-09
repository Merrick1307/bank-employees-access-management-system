"""Applications serializers."""
from rest_framework import serializers

from .models import Application, Entitlement, AccessPackage, EmployeeEntitlement


class ApplicationListSerializer(serializers.ModelSerializer):
    """Application list view."""
    business_owner_email = serializers.EmailField(
        source="business_owner.email", read_only=True
    )
    entitlement_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Application
        fields = [
            "id", "code", "name", "description", "risk_level", "status",
            "business_owner_email", "is_sox_relevant", "is_pci_relevant",
            "entitlement_count"
        ]
    
    def get_entitlement_count(self, obj):
        return obj.entitlements.filter(is_active=True).count()


class ApplicationDetailSerializer(serializers.ModelSerializer):
    """Application detail view."""
    business_owner_email = serializers.EmailField(
        source="business_owner.email", read_only=True
    )
    technical_owner_email = serializers.EmailField(
        source="technical_owner.email", read_only=True
    )
    
    class Meta:
        model = Application
        fields = [
            "id", "code", "name", "description", "hex_resource_prefix",
            "risk_level", "status",
            "business_owner_email", "technical_owner_email",
            "is_sox_relevant", "is_pci_relevant", "is_glba_relevant",
            "data_classification",
            "requires_manager_approval", "requires_owner_approval",
            "requires_security_approval", "auto_approve_for_roles",
            "certification_frequency_days", "last_certification_date",
            "url", "documentation_url", "support_contact",
            "created_at", "updated_at"
        ]


class EntitlementSerializer(serializers.ModelSerializer):
    """Entitlement details."""
    application_code = serializers.CharField(source="application.code", read_only=True)
    application_name = serializers.CharField(source="application.name", read_only=True)
    conflicts_with_codes = serializers.SerializerMethodField()
    
    class Meta:
        model = Entitlement
        fields = [
            "id", "code", "name", "description", "entitlement_type",
            "application_code", "application_name",
            "hex_resource", "hex_actions", "hex_conditions",
            "is_privileged", "is_sensitive", "risk_score",
            "conflicts_with_codes", "requires_additional_approval",
            "is_active"
        ]
    
    def get_conflicts_with_codes(self, obj):
        return list(obj.conflicts_with.values_list("code", flat=True))


class AccessPackageSerializer(serializers.ModelSerializer):
    """Access package details."""
    entitlements = EntitlementSerializer(many=True, read_only=True)
    owner_email = serializers.EmailField(source="owner.email", read_only=True)
    sod_violations = serializers.SerializerMethodField()
    
    class Meta:
        model = AccessPackage
        fields = [
            "id", "code", "name", "description",
            "entitlements", "recommended_for_roles",
            "owner_email", "requires_approval",
            "sod_violations", "is_active"
        ]
    
    def get_sod_violations(self, obj):
        violations = obj.check_sod_violations()
        return [
            {"entitlement_a": str(a), "entitlement_b": str(b)}
            for a, b in violations
        ]


class EmployeeEntitlementSerializer(serializers.ModelSerializer):
    """Employee's current entitlements."""
    entitlement = EntitlementSerializer(read_only=True)
    granted_by_email = serializers.EmailField(
        source="granted_by.email", read_only=True
    )
    source_display = serializers.CharField(source="get_source_display", read_only=True)
    
    class Meta:
        model = EmployeeEntitlement
        fields = [
            "id", "entitlement", "hex_policy_id",
            "source", "source_display",
            "granted_at", "granted_by_email", "expires_at",
            "last_certified_at", "is_active", "is_expired"
        ]


class MyAccessSerializer(serializers.Serializer):
    """Current user's access summary."""
    entitlements = EmployeeEntitlementSerializer(many=True)
    applications = serializers.SerializerMethodField()
    
    def get_applications(self, obj):
        apps = set()
        for ent in obj["entitlements"]:
            apps.add(ent.entitlement.application.code)
        return list(apps)
