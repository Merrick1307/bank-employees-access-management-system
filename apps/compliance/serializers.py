"""Compliance serializers."""
from rest_framework import serializers

from .models import SoDRule, SoDViolation, ComplianceReport


class SoDRuleSerializer(serializers.ModelSerializer):
    """SoD rule details."""
    severity_display = serializers.CharField(source="get_severity_display", read_only=True)
    rule_type_display = serializers.CharField(source="get_rule_type_display", read_only=True)
    owner_email = serializers.EmailField(source="owner.email", read_only=True)
    violation_count = serializers.SerializerMethodField()
    
    class Meta:
        model = SoDRule
        fields = [
            "id", "code", "name", "description",
            "rule_type", "rule_type_display",
            "severity", "severity_display", "status",
            "side_a_description", "side_b_description",
            "regulatory_reference", "control_id",
            "block_request", "require_approval",
            "owner_email", "violation_count",
            "created_at"
        ]
    
    def get_violation_count(self, obj):
        return obj.violations.filter(
            status__in=[SoDViolation.Status.OPEN, SoDViolation.Status.UNDER_REVIEW]
        ).count()


class SoDViolationListSerializer(serializers.ModelSerializer):
    """Violation list view."""
    rule_code = serializers.CharField(source="rule.code", read_only=True)
    rule_name = serializers.CharField(source="rule.name", read_only=True)
    rule_severity = serializers.CharField(source="rule.severity", read_only=True)
    employee_email = serializers.EmailField(source="employee.email", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    
    class Meta:
        model = SoDViolation
        fields = [
            "id", "rule_code", "rule_name", "rule_severity",
            "employee_email", "status", "status_display",
            "detected_at", "risk_accepted", "remediated_at"
        ]


class SoDViolationDetailSerializer(serializers.ModelSerializer):
    """Violation detail view."""
    rule = SoDRuleSerializer(read_only=True)
    employee_email = serializers.EmailField(source="employee.email", read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    risk_accepted_by_email = serializers.EmailField(
        source="risk_accepted_by.email", read_only=True
    )
    remediated_by_email = serializers.EmailField(
        source="remediated_by.email", read_only=True
    )
    
    class Meta:
        model = SoDViolation
        fields = [
            "id", "rule", "employee_email", "employee_name",
            "status", "status_display",
            "detected_at", "detected_by",
            "risk_accepted", "risk_accepted_by_email", "risk_accepted_at",
            "risk_acceptance_justification", "risk_acceptance_expires",
            "remediation_plan", "remediation_due_date",
            "remediated_at", "remediated_by_email",
            "notes", "created_at"
        ]


class RiskAcceptanceSerializer(serializers.Serializer):
    """Risk acceptance action."""
    justification = serializers.CharField(required=True, min_length=20)
    expires_at = serializers.DateTimeField(required=False, allow_null=True)


class RemediationPlanSerializer(serializers.Serializer):
    """Set remediation plan."""
    plan = serializers.CharField(required=True, min_length=20)
    due_date = serializers.DateField(required=True)


class ComplianceReportSerializer(serializers.ModelSerializer):
    """Compliance report."""
    report_type_display = serializers.CharField(source="get_report_type_display", read_only=True)
    generated_by_email = serializers.EmailField(source="generated_by.email", read_only=True)
    
    class Meta:
        model = ComplianceReport
        fields = [
            "id", "name", "report_type", "report_type_display",
            "description", "date_from", "date_to",
            "generated_at", "generated_by_email",
            "report_data", "file"
        ]


class ComplianceDashboardSerializer(serializers.Serializer):
    """Compliance dashboard summary."""
    total_sod_rules = serializers.IntegerField()
    active_violations = serializers.IntegerField()
    pending_certifications = serializers.IntegerField()
    overdue_certifications = serializers.IntegerField()
    risk_accepted_violations = serializers.IntegerField()
    recent_violations = SoDViolationListSerializer(many=True)
