"""
Access Request models for BEAMS.

Handles the full lifecycle of access requests from submission to provisioning.
"""
import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords


class AccessRequest(models.Model):
    """
    Access request from an employee.
    
    Tracks the request through approval workflow to provisioning.
    """
    
    class RequestType(models.TextChoices):
        STANDARD = "standard", "Standard Access"
        CUSTOM = "custom", "Custom Access"
        TEMPORARY = "temporary", "Temporary Access"
        EMERGENCY = "emergency", "Emergency Access"
        ROLE_CHANGE = "role_change", "Role Change"
        REVOCATION = "revocation", "Access Revocation"
    
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING = "pending", "Pending Approval"
        IN_REVIEW = "in_review", "In Review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        PROVISIONING = "provisioning", "Provisioning"
        PROVISIONED = "provisioned", "Provisioned"
        FAILED = "failed", "Provisioning Failed"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"
    
    class Priority(models.TextChoices):
        LOW = "low", "Low"
        NORMAL = "normal", "Normal"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"
    
    # Identifiers
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request_number = models.CharField(max_length=20, unique=True, editable=False)
    
    # Request details
    request_type = models.CharField(
        max_length=20,
        choices=RequestType.choices,
        default=RequestType.STANDARD
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.NORMAL
    )
    
    # Requester
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="access_requests"
    )
    on_behalf_of = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="requests_on_behalf",
        null=True,
        blank=True,
        help_text="If requesting for someone else"
    )
    
    # What is being requested
    application = models.ForeignKey(
        "applications.Application",
        on_delete=models.PROTECT,
        related_name="access_requests"
    )
    entitlements = models.ManyToManyField(
        "applications.Entitlement",
        related_name="access_requests",
        blank=True
    )
    
    # HEX IAM policy details
    requested_resource = models.CharField(max_length=100)
    requested_actions = models.JSONField(default=list)
    requested_conditions = models.JSONField(default=dict, blank=True)
    
    # Business justification
    business_justification = models.TextField()
    project_code = models.CharField(max_length=50, blank=True)
    
    # Temporal constraints
    requested_start_date = models.DateTimeField(default=timezone.now)
    requested_end_date = models.DateTimeField(
        null=True, 
        blank=True,
        help_text="Leave blank for permanent access"
    )
    
    # Risk assessment
    risk_score = models.IntegerField(default=0)
    sod_violations = models.JSONField(default=list, blank=True)
    requires_risk_acceptance = models.BooleanField(default=False)
    
    # Timestamps
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    provisioned_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Metadata
    notes = models.TextField(blank=True)
    
    history = HistoricalRecords()
    
    class Meta:
        verbose_name = "Access Request"
        verbose_name_plural = "Access Requests"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["requester", "status"]),
            models.Index(fields=["request_type", "status"]),
            models.Index(fields=["application", "status"]),
            models.Index(fields=["created_at"]),
        ]
    
    def __str__(self):
        return f"{self.request_number} - {self.application}"
    
    def save(self, *args, **kwargs):
        if not self.request_number:
            self.request_number = self._generate_request_number()
        super().save(*args, **kwargs)
    
    def _generate_request_number(self) -> str:
        """Generate unique request number."""
        from django.utils import timezone
        prefix = "AR"
        date_str = timezone.now().strftime("%Y%m%d")
        count = AccessRequest.objects.filter(
            request_number__startswith=f"{prefix}{date_str}"
        ).count() + 1
        return f"{prefix}{date_str}{count:04d}"
    
    @property
    def beneficiary(self):
        """Get the employee who will receive access."""
        return self.on_behalf_of or self.requester
    
    @property
    def is_pending(self) -> bool:
        return self.status in [self.Status.PENDING, self.Status.IN_REVIEW]
    
    @property
    def is_temporary(self) -> bool:
        return self.requested_end_date is not None
    
    def submit(self):
        """Submit request for approval."""
        if self.status != self.Status.DRAFT:
            raise ValueError("Only draft requests can be submitted")
        self.status = self.Status.PENDING
        self.submitted_at = timezone.now()
        self.save()
    
    def cancel(self, reason: str = None):
        """Cancel the request."""
        if self.status in [self.Status.PROVISIONED, self.Status.FAILED]:
            raise ValueError("Cannot cancel completed requests")
        self.status = self.Status.CANCELLED
        if reason:
            self.notes = f"{self.notes}\nCancellation reason: {reason}".strip()
        self.save()


class ApprovalStep(models.Model):
    """
    Individual approval step in the workflow.
    
    Supports multi-level, parallel, and sequential approvals.
    """
    
    class StepType(models.TextChoices):
        MANAGER = "manager", "Manager Approval"
        RESOURCE_OWNER = "resource_owner", "Resource Owner"
        SECURITY = "security", "Security Review"
        COMPLIANCE = "compliance", "Compliance Review"
        RISK = "risk", "Risk Acceptance"
        FINAL = "final", "Final Approval"
    
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In Progress"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        SKIPPED = "skipped", "Skipped"
        ESCALATED = "escalated", "Escalated"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    access_request = models.ForeignKey(
        AccessRequest,
        on_delete=models.CASCADE,
        related_name="approval_steps"
    )
    
    step_type = models.CharField(max_length=20, choices=StepType.choices)
    step_order = models.PositiveIntegerField(default=1)
    is_parallel = models.BooleanField(
        default=False,
        help_text="If True, can run in parallel with other steps at same order"
    )
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    
    # Assignees
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_approvals"
    )
    assigned_group = models.ForeignKey(
        "employees.EmployeeGroup",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_approvals"
    )
    
    # Decision
    decision_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approval_decisions"
    )
    decision_at = models.DateTimeField(null=True, blank=True)
    comments = models.TextField(blank=True)
    
    # Delegation
    delegated_from = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="delegated_approvals"
    )
    
    # SLA tracking
    due_date = models.DateTimeField(null=True, blank=True)
    escalated_at = models.DateTimeField(null=True, blank=True)
    reminder_sent = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    history = HistoricalRecords()
    
    class Meta:
        verbose_name = "Approval Step"
        verbose_name_plural = "Approval Steps"
        ordering = ["access_request", "step_order"]
        unique_together = ["access_request", "step_type", "step_order"]
    
    def __str__(self):
        return f"{self.access_request.request_number} - {self.get_step_type_display()}"
    
    def approve(self, approver, comments: str = None):
        """Approve this step."""
        self.status = self.Status.APPROVED
        self.decision_by = approver
        self.decision_at = timezone.now()
        if comments:
            self.comments = comments
        self.save()
    
    def reject(self, approver, comments: str):
        """Reject this step."""
        self.status = self.Status.REJECTED
        self.decision_by = approver
        self.decision_at = timezone.now()
        self.comments = comments
        self.save()
        
        # Reject the entire request
        self.access_request.status = AccessRequest.Status.REJECTED
        self.access_request.save()
    
    def escalate(self, escalate_to):
        """Escalate to another approver."""
        self.status = self.Status.ESCALATED
        self.escalated_at = timezone.now()
        self.assigned_to = escalate_to
        self.save()


class ProvisioningRecord(models.Model):
    """
    Record of access provisioning/deprovisioning actions.
    
    Links access request to actual HEX IAM policy changes.
    """
    
    class Action(models.TextChoices):
        PROVISION = "provision", "Provision"
        DEPROVISION = "deprovision", "Deprovision"
        MODIFY = "modify", "Modify"
    
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In Progress"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"
        ROLLED_BACK = "rolled_back", "Rolled Back"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    access_request = models.ForeignKey(
        AccessRequest,
        on_delete=models.PROTECT,
        related_name="provisioning_records",
        null=True,
        blank=True
    )
    
    action = models.CharField(max_length=20, choices=Action.choices)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    
    # Target
    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="provisioning_records"
    )
    application = models.ForeignKey(
        "applications.Application",
        on_delete=models.PROTECT
    )
    
    # HEX IAM policy details
    hex_policy_id = models.CharField(max_length=100)
    hex_resource = models.CharField(max_length=100)
    hex_actions = models.JSONField(default=list)
    hex_conditions = models.JSONField(default=dict, blank=True)
    
    # Execution details
    executed_at = models.DateTimeField(null=True, blank=True)
    executed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="executed_provisions"
    )
    
    # Response from HEX IAM
    hex_response = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    
    # Rollback info
    rollback_of = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rollback_records"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    history = HistoricalRecords()
    
    class Meta:
        verbose_name = "Provisioning Record"
        verbose_name_plural = "Provisioning Records"
        ordering = ["-created_at"]
    
    def __str__(self):
        return f"{self.get_action_display()} - {self.employee} - {self.application}"
