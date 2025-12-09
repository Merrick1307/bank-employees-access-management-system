"""
Access Request Service - Business logic for access request workflow.
"""
import logging
from datetime import timedelta
from typing import Optional
from asgiref.sync import async_to_sync

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.core.hex_iam_client import hex_iam_client, HexIAMError
from apps.core.exceptions import AccessRequestError, ProvisioningError, SoDViolationError
from apps.audit.models import AuditLog
from .models import AccessRequest, ApprovalStep, ProvisioningRecord

logger = logging.getLogger(__name__)


class AccessRequestService:
    """
    Service for managing access request lifecycle.
    
    Handles:
    - Request submission and validation
    - SoD violation detection
    - Approval workflow creation
    - Provisioning to HEX IAM
    """
    
    def __init__(self):
        self.config = settings.ACCESS_REQUEST
    
    @transaction.atomic
    def submit_request(self, access_request: AccessRequest, submitter) -> AccessRequest:
        """
        Submit access request for approval.
        
        1. Validate request
        2. Check SoD violations
        3. Calculate risk score
        4. Create approval workflow
        5. Set status to pending
        """
        if access_request.status != AccessRequest.Status.DRAFT:
            raise AccessRequestError("Only draft requests can be submitted")
        
        # Check for SoD violations
        violations = self._check_sod_violations(access_request)
        if violations:
            access_request.sod_violations = violations
            access_request.requires_risk_acceptance = True
            
            # Check if blocking violations
            blocking = [v for v in violations if v.get("blocking")]
            if blocking:
                raise SoDViolationError(
                    "Request blocked due to SoD violations",
                    violations=blocking
                )
        
        # Calculate risk score
        access_request.risk_score = self._calculate_risk_score(access_request)
        
        # Create approval workflow
        self._create_approval_workflow(access_request)
        
        # Update status
        access_request.status = AccessRequest.Status.PENDING
        access_request.submitted_at = timezone.now()
        access_request.save()
        
        # Trigger notifications (async)
        self._notify_approvers(access_request)
        
        return access_request
    
    @transaction.atomic
    def approve_request(
        self,
        access_request: AccessRequest,
        approver,
        comments: str = ""
    ) -> AccessRequest:
        """
        Approve access request step.
        
        If all steps approved, trigger provisioning.
        """
        # Find approver's pending step
        step = access_request.approval_steps.filter(
            assigned_to=approver,
            status=ApprovalStep.Status.PENDING
        ).first()
        
        if not step:
            # Check if assigned to a group the approver belongs to
            step = access_request.approval_steps.filter(
                assigned_group__members=approver,
                status=ApprovalStep.Status.PENDING
            ).first()
        
        if not step:
            raise AccessRequestError("No pending approval step found for this approver")
        
        # Approve the step
        step.approve(approver, comments)
        
        # Check if all steps are approved
        pending_steps = access_request.approval_steps.filter(
            status=ApprovalStep.Status.PENDING
        ).exists()
        
        if not pending_steps:
            # All approved - trigger provisioning
            access_request.status = AccessRequest.Status.APPROVED
            access_request.approved_at = timezone.now()
            access_request.save()
            
            # Provision access
            self._provision_access(access_request)
        else:
            access_request.status = AccessRequest.Status.IN_REVIEW
            access_request.save()
        
        return access_request
    
    @transaction.atomic
    def reject_request(
        self,
        access_request: AccessRequest,
        rejector,
        comments: str
    ) -> AccessRequest:
        """Reject access request."""
        step = access_request.approval_steps.filter(
            assigned_to=rejector,
            status=ApprovalStep.Status.PENDING
        ).first()
        
        if not step:
            step = access_request.approval_steps.filter(
                assigned_group__members=rejector,
                status=ApprovalStep.Status.PENDING
            ).first()
        
        if not step:
            raise AccessRequestError("No pending approval step found for this approver")
        
        step.reject(rejector, comments)
        
        # Request is rejected
        access_request.status = AccessRequest.Status.REJECTED
        access_request.save()
        
        # Notify requester
        self._notify_requester_rejected(access_request, comments)
        
        return access_request
    
    def _check_sod_violations(self, access_request: AccessRequest) -> list:
        """Check for Segregation of Duties violations."""
        from apps.compliance.models import SoDRule
        
        violations = []
        beneficiary = access_request.beneficiary
        
        # Get requested entitlements
        requested_entitlements = set(access_request.entitlements.all())
        
        # Check each active SoD rule
        for rule in SoDRule.objects.filter(status=SoDRule.Status.ACTIVE):
            # Check if request + existing access violates rule
            if self._violates_rule(rule, beneficiary, requested_entitlements):
                violations.append({
                    "rule_id": str(rule.id),
                    "rule_code": rule.code,
                    "rule_name": rule.name,
                    "severity": rule.severity,
                    "blocking": rule.block_request,
                    "description": f"{rule.side_a_description} conflicts with {rule.side_b_description}"
                })
        
        return violations
    
    def _violates_rule(self, rule, employee, requested_entitlements) -> bool:
        """Check if access violates a specific SoD rule."""
        from apps.applications.models import EmployeeEntitlement
        
        # Get employee's existing entitlements
        existing = set(
            EmployeeEntitlement.objects.filter(
                employee=employee,
                is_active=True
            ).values_list("entitlement_id", flat=True)
        )
        
        # Combine existing + requested
        all_entitlements = existing | {e.id for e in requested_entitlements}
        
        # Check rule sides
        side_a = set(rule.side_a_entitlements.values_list("id", flat=True))
        side_b = set(rule.side_b_entitlements.values_list("id", flat=True))
        
        has_a = bool(all_entitlements & side_a)
        has_b = bool(all_entitlements & side_b)
        
        return has_a and has_b
    
    def _calculate_risk_score(self, access_request: AccessRequest) -> int:
        """Calculate risk score for the request."""
        score = 0
        
        # Application risk
        app = access_request.application
        risk_weights = {
            "low": 1,
            "medium": 5,
            "high": 10,
            "critical": 20
        }
        score += risk_weights.get(app.risk_level, 5)
        
        # Entitlement risk
        for ent in access_request.entitlements.all():
            if ent.is_privileged:
                score += 15
            if ent.is_sensitive:
                score += 10
            score += ent.risk_score
        
        # Compliance flags
        if app.is_sox_relevant:
            score += 5
        if app.is_pci_relevant:
            score += 10
        
        # SoD violations
        score += len(access_request.sod_violations) * 10
        
        # Emergency/temporary access
        if access_request.request_type == AccessRequest.RequestType.EMERGENCY:
            score += 20
        
        return score
    
    def _create_approval_workflow(self, access_request: AccessRequest):
        """Create approval steps based on application configuration."""
        app = access_request.application
        beneficiary = access_request.beneficiary
        step_order = 1
        
        # Manager approval
        if app.requires_manager_approval and beneficiary.manager:
            ApprovalStep.objects.create(
                access_request=access_request,
                step_type=ApprovalStep.StepType.MANAGER,
                step_order=step_order,
                assigned_to=beneficiary.manager,
                due_date=timezone.now() + timedelta(hours=self.config["ESCALATION_HOURS"])
            )
            step_order += 1
        
        # Resource owner approval
        if app.requires_owner_approval and app.business_owner:
            ApprovalStep.objects.create(
                access_request=access_request,
                step_type=ApprovalStep.StepType.RESOURCE_OWNER,
                step_order=step_order,
                assigned_to=app.business_owner,
                due_date=timezone.now() + timedelta(hours=self.config["ESCALATION_HOURS"])
            )
            step_order += 1
        
        # Security approval (for high risk)
        if app.requires_security_approval or access_request.risk_score >= 20:
            ApprovalStep.objects.create(
                access_request=access_request,
                step_type=ApprovalStep.StepType.SECURITY,
                step_order=step_order,
                due_date=timezone.now() + timedelta(hours=self.config["ESCALATION_HOURS"])
            )
            step_order += 1
        
        # Risk acceptance (for SoD violations)
        if access_request.requires_risk_acceptance:
            ApprovalStep.objects.create(
                access_request=access_request,
                step_type=ApprovalStep.StepType.RISK,
                step_order=step_order,
                due_date=timezone.now() + timedelta(hours=self.config["ESCALATION_HOURS"])
            )
    
    def _provision_access(self, access_request: AccessRequest):
        """Provision access to HEX IAM."""
        from .tasks import provision_access_task
        
        access_request.status = AccessRequest.Status.PROVISIONING
        access_request.save()
        
        # Queue provisioning task
        provision_access_task.delay(str(access_request.id))
    
    def _notify_approvers(self, access_request: AccessRequest):
        """Send notifications to approvers."""
        from .tasks import send_approval_notification_task
        
        pending_steps = access_request.approval_steps.filter(
            status=ApprovalStep.Status.PENDING
        )
        
        for step in pending_steps:
            if step.assigned_to:
                send_approval_notification_task.delay(
                    str(access_request.id),
                    str(step.id),
                    step.assigned_to.email
                )
    
    def _notify_requester_rejected(self, access_request: AccessRequest, reason: str):
        """Notify requester of rejection."""
        from .tasks import send_rejection_notification_task
        
        send_rejection_notification_task.delay(
            str(access_request.id),
            access_request.requester.email,
            reason
        )


class ProvisioningService:
    """
    Service for provisioning access to HEX IAM.
    """
    
    def provision(self, access_request: AccessRequest, admin_token: str) -> bool:
        """
        Provision access by creating HEX IAM policies.
        
        Returns True if all provisioning successful.
        """
        beneficiary = access_request.beneficiary
        success = True
        
        for entitlement in access_request.entitlements.all():
            record = ProvisioningRecord.objects.create(
                access_request=access_request,
                action=ProvisioningRecord.Action.PROVISION,
                employee=beneficiary,
                application=access_request.application,
                hex_policy_id=entitlement.get_hex_policy_id(beneficiary),
                hex_resource=entitlement.hex_resource,
                hex_actions=entitlement.hex_actions,
                hex_conditions=entitlement.hex_conditions
            )
            
            try:
                record.status = ProvisioningRecord.Status.IN_PROGRESS
                record.save()
                
                # Create policy in HEX IAM
                result = async_to_sync(hex_iam_client.create_policy)(
                    token=admin_token,
                    user_id=beneficiary.hex_user_id,
                    tenant_id=beneficiary.hex_tenant_id,
                    policy_id=record.hex_policy_id,
                    resource=record.hex_resource,
                    actions=record.hex_actions,
                    conditions=record.hex_conditions
                )
                
                record.status = ProvisioningRecord.Status.SUCCESS
                record.hex_response = result
                record.executed_at = timezone.now()
                record.save()
                
                # Create employee entitlement record
                from apps.applications.models import EmployeeEntitlement
                EmployeeEntitlement.objects.create(
                    employee=beneficiary,
                    entitlement=entitlement,
                    hex_policy_id=record.hex_policy_id,
                    source=EmployeeEntitlement.Source.REQUEST,
                    access_request=access_request,
                    expires_at=access_request.requested_end_date
                )
                
                AuditLog.log(
                    AuditLog.EventType.ACCESS_GRANTED,
                    f"Access granted: {entitlement.code} to {beneficiary.email}",
                    target=entitlement,
                    access_request_id=access_request.id,
                    application_id=access_request.application.id,
                    entitlement_id=entitlement.id
                )
                
            except HexIAMError as e:
                logger.error(f"Provisioning failed for {entitlement.code}: {e}")
                record.status = ProvisioningRecord.Status.FAILED
                record.error_message = str(e)
                record.save()
                success = False
                
                AuditLog.log(
                    AuditLog.EventType.PROVISIONING_FAILED,
                    f"Provisioning failed: {entitlement.code} - {e}",
                    severity="error",
                    access_request_id=access_request.id,
                    entitlement_id=entitlement.id
                )
        
        return success
    
    def deprovision(
        self,
        employee,
        entitlement,
        admin_token: str,
        reason: str = "revoked"
    ) -> bool:
        """Deprovision access by deleting HEX IAM policy."""
        from apps.applications.models import EmployeeEntitlement
        
        try:
            emp_ent = EmployeeEntitlement.objects.get(
                employee=employee,
                entitlement=entitlement,
                is_active=True
            )
        except EmployeeEntitlement.DoesNotExist:
            return False
        
        record = ProvisioningRecord.objects.create(
            action=ProvisioningRecord.Action.DEPROVISION,
            employee=employee,
            application=entitlement.application,
            hex_policy_id=emp_ent.hex_policy_id,
            hex_resource=entitlement.hex_resource,
            hex_actions=entitlement.hex_actions
        )
        
        try:
            record.status = ProvisioningRecord.Status.IN_PROGRESS
            record.save()
            
            # Delete policy in HEX IAM
            async_to_sync(hex_iam_client.delete_policy)(
                token=admin_token,
                user_id=employee.hex_user_id,
                tenant_id=employee.hex_tenant_id,
                policy_id=emp_ent.hex_policy_id
            )
            
            record.status = ProvisioningRecord.Status.SUCCESS
            record.executed_at = timezone.now()
            record.save()
            
            # Mark entitlement as inactive
            emp_ent.is_active = False
            emp_ent.save()
            
            AuditLog.log(
                AuditLog.EventType.ACCESS_REVOKED,
                f"Access revoked: {entitlement.code} from {employee.email}",
                target=entitlement,
                application_id=entitlement.application.id,
                entitlement_id=entitlement.id,
                metadata={"reason": reason}
            )
            
            return True
            
        except HexIAMError as e:
            logger.error(f"Deprovisioning failed: {e}")
            record.status = ProvisioningRecord.Status.FAILED
            record.error_message = str(e)
            record.save()
            return False
