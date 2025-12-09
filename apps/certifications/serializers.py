"""Certifications serializers."""
from rest_framework import serializers

from .models import CertificationCampaign, CertificationItem
from apps.applications.serializers import EmployeeEntitlementSerializer


class CertificationCampaignListSerializer(serializers.ModelSerializer):
    """Campaign list view."""
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    campaign_type_display = serializers.CharField(source="get_campaign_type_display", read_only=True)
    completion_rate = serializers.FloatField(read_only=True)
    total_items = serializers.SerializerMethodField()
    
    class Meta:
        model = CertificationCampaign
        fields = [
            "id", "name", "campaign_type", "campaign_type_display",
            "status", "status_display",
            "scheduled_start", "scheduled_end",
            "completion_rate", "total_items", "is_overdue"
        ]
    
    def get_total_items(self, obj):
        return obj.certification_items.count()


class CertificationCampaignDetailSerializer(serializers.ModelSerializer):
    """Campaign detail view."""
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    campaign_type_display = serializers.CharField(source="get_campaign_type_display", read_only=True)
    created_by_email = serializers.EmailField(source="created_by.email", read_only=True)
    completion_rate = serializers.FloatField(read_only=True)
    statistics = serializers.SerializerMethodField()
    
    class Meta:
        model = CertificationCampaign
        fields = [
            "id", "name", "description", "campaign_type", "campaign_type_display",
            "status", "status_display",
            "scheduled_start", "scheduled_end", "actual_start", "actual_end",
            "reminder_days", "escalation_enabled", "escalation_after_days",
            "auto_revoke_uncertified", "include_privileged_only",
            "created_by_email", "completion_rate", "statistics",
            "created_at", "updated_at"
        ]
    
    def get_statistics(self, obj):
        items = obj.certification_items.all()
        return {
            "total": items.count(),
            "pending": items.filter(status=CertificationItem.Status.PENDING).count(),
            "certified": items.filter(status=CertificationItem.Status.CERTIFIED).count(),
            "revoked": items.filter(status=CertificationItem.Status.REVOKED).count(),
            "delegated": items.filter(status=CertificationItem.Status.DELEGATED).count(),
        }


class CertificationItemSerializer(serializers.ModelSerializer):
    """Certification item details."""
    campaign_name = serializers.CharField(source="campaign.name", read_only=True)
    employee_email = serializers.EmailField(source="employee.email", read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    entitlement_info = EmployeeEntitlementSerializer(source="employee_entitlement", read_only=True)
    reviewer_email = serializers.EmailField(source="reviewer.email", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    
    class Meta:
        model = CertificationItem
        fields = [
            "id", "campaign_name", "employee_email", "employee_name",
            "entitlement_info", "reviewer_email",
            "status", "status_display",
            "decision_by", "decision_at", "justification",
            "risk_score_at_review", "sod_violations_at_review",
            "created_at"
        ]


class CertifyActionSerializer(serializers.Serializer):
    """Certify action."""
    justification = serializers.CharField(required=False, allow_blank=True)


class RevokeActionSerializer(serializers.Serializer):
    """Revoke action."""
    justification = serializers.CharField(required=True, min_length=10)


class BulkCertifySerializer(serializers.Serializer):
    """Bulk certify multiple items."""
    item_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1
    )
    justification = serializers.CharField(required=False, allow_blank=True)
