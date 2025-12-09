"""Access Request serializers."""
from rest_framework import serializers
from django.utils import timezone

from .models import AccessRequest, ApprovalStep, ProvisioningRecord
from apps.applications.models import Application, Entitlement


class EntitlementSerializer(serializers.ModelSerializer):
    """Entitlement summary for access requests."""
    application_name = serializers.CharField(source="application.name", read_only=True)
    
    class Meta:
        model = Entitlement
        fields = [
            "id", "code", "name", "description", "application_name",
            "hex_resource", "hex_actions", "is_privileged", "is_sensitive"
        ]


class ApprovalStepSerializer(serializers.ModelSerializer):
    """Approval step details."""
    assigned_to_email = serializers.EmailField(source="assigned_to.email", read_only=True)
    decision_by_email = serializers.EmailField(source="decision_by.email", read_only=True)
    step_type_display = serializers.CharField(source="get_step_type_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    
    class Meta:
        model = ApprovalStep
        fields = [
            "id", "step_type", "step_type_display", "step_order", "is_parallel",
            "status", "status_display", "assigned_to_email", "decision_by_email",
            "decision_at", "comments", "due_date"
        ]
        read_only_fields = ["id", "decision_by_email", "decision_at"]


class AccessRequestListSerializer(serializers.ModelSerializer):
    """Access request list view."""
    requester_email = serializers.EmailField(source="requester.email", read_only=True)
    beneficiary_email = serializers.EmailField(source="beneficiary.email", read_only=True)
    application_name = serializers.CharField(source="application.name", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    request_type_display = serializers.CharField(source="get_request_type_display", read_only=True)
    
    class Meta:
        model = AccessRequest
        fields = [
            "id", "request_number", "request_type", "request_type_display",
            "status", "status_display", "priority",
            "requester_email", "beneficiary_email", "application_name",
            "requested_resource", "requested_actions",
            "submitted_at", "created_at"
        ]


class AccessRequestDetailSerializer(serializers.ModelSerializer):
    """Access request detail view."""
    requester_email = serializers.EmailField(source="requester.email", read_only=True)
    requester_name = serializers.CharField(source="requester.full_name", read_only=True)
    beneficiary_email = serializers.EmailField(source="beneficiary.email", read_only=True)
    beneficiary_name = serializers.CharField(source="beneficiary.full_name", read_only=True)
    application_name = serializers.CharField(source="application.name", read_only=True)
    application_code = serializers.CharField(source="application.code", read_only=True)
    entitlements = EntitlementSerializer(many=True, read_only=True)
    approval_steps = ApprovalStepSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    request_type_display = serializers.CharField(source="get_request_type_display", read_only=True)
    
    class Meta:
        model = AccessRequest
        fields = [
            "id", "request_number", "request_type", "request_type_display",
            "status", "status_display", "priority",
            "requester_email", "requester_name",
            "beneficiary_email", "beneficiary_name",
            "application_name", "application_code",
            "entitlements", "requested_resource", "requested_actions", "requested_conditions",
            "business_justification", "project_code",
            "requested_start_date", "requested_end_date",
            "risk_score", "sod_violations", "requires_risk_acceptance",
            "approval_steps",
            "submitted_at", "approved_at", "provisioned_at", "expires_at",
            "notes", "created_at", "updated_at"
        ]
        read_only_fields = [
            "id", "request_number", "status", "risk_score", "sod_violations",
            "submitted_at", "approved_at", "provisioned_at"
        ]


class AccessRequestCreateSerializer(serializers.ModelSerializer):
    """Create new access request."""
    entitlement_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False
    )
    on_behalf_of_id = serializers.UUIDField(required=False, allow_null=True)
    
    class Meta:
        model = AccessRequest
        fields = [
            "request_type", "priority", "application", "entitlement_ids",
            "on_behalf_of_id", "requested_resource", "requested_actions",
            "requested_conditions", "business_justification", "project_code",
            "requested_start_date", "requested_end_date"
        ]
    
    def validate_application(self, value):
        if value.status != Application.Status.ACTIVE:
            raise serializers.ValidationError("Application is not active")
        return value
    
    def validate_entitlement_ids(self, value):
        if not value:
            return value
        
        entitlements = Entitlement.objects.filter(id__in=value, is_active=True)
        if len(entitlements) != len(value):
            raise serializers.ValidationError("One or more entitlements not found or inactive")
        return value
    
    def validate(self, data):
        # Validate end date is after start date
        if data.get("requested_end_date"):
            if data["requested_end_date"] <= data.get("requested_start_date", timezone.now()):
                raise serializers.ValidationError({
                    "requested_end_date": "End date must be after start date"
                })
        
        # Validate entitlements belong to application
        if data.get("entitlement_ids"):
            app = data["application"]
            invalid = Entitlement.objects.filter(
                id__in=data["entitlement_ids"]
            ).exclude(application=app).exists()
            if invalid:
                raise serializers.ValidationError({
                    "entitlement_ids": "All entitlements must belong to the selected application"
                })
        
        return data
    
    def create(self, validated_data):
        entitlement_ids = validated_data.pop("entitlement_ids", [])
        on_behalf_of_id = validated_data.pop("on_behalf_of_id", None)
        
        request = self.context["request"]
        validated_data["requester"] = request.user
        
        if on_behalf_of_id:
            from apps.employees.models import Employee
            validated_data["on_behalf_of"] = Employee.objects.get(id=on_behalf_of_id)
        
        access_request = AccessRequest.objects.create(**validated_data)
        
        if entitlement_ids:
            entitlements = Entitlement.objects.filter(id__in=entitlement_ids)
            access_request.entitlements.set(entitlements)
        
        return access_request


class ApprovalActionSerializer(serializers.Serializer):
    """Serializer for approval/rejection actions."""
    comments = serializers.CharField(required=False, allow_blank=True)


class RejectActionSerializer(serializers.Serializer):
    """Serializer for rejection action."""
    comments = serializers.CharField(required=True, min_length=10)


class DelegateActionSerializer(serializers.Serializer):
    """Serializer for delegation action."""
    delegate_to_id = serializers.UUIDField(required=True)
    comments = serializers.CharField(required=False, allow_blank=True)


class ProvisioningRecordSerializer(serializers.ModelSerializer):
    """Provisioning record details."""
    employee_email = serializers.EmailField(source="employee.email", read_only=True)
    application_name = serializers.CharField(source="application.name", read_only=True)
    
    class Meta:
        model = ProvisioningRecord
        fields = [
            "id", "action", "status", "employee_email", "application_name",
            "hex_policy_id", "hex_resource", "hex_actions",
            "executed_at", "error_message", "created_at"
        ]
