"""
Certification models for BEAMS.

Handles periodic access certification campaigns for compliance.
"""
import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords


class CertificationCampaign(models.Model):
    """
    Access certification campaign.
    
    Periodic review of employee access to ensure compliance.
    """
    
    class CampaignType(models.TextChoices):
        MANAGER = "manager", "Manager Review"
        APPLICATION = "application", "Application Owner Review"
        PRIVILEGED = "privileged", "Privileged Access Review"
        SOD = "sod", "SoD Review"
        FULL = "full", "Full Access Review"
    
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SCHEDULED = "scheduled", "Scheduled"
        ACTIVE = "active", "Active"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Campaign info
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    campaign_type = models.CharField(
        max_length=20,
        choices=CampaignType.choices,
        default=CampaignType.MANAGER
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )
    
    # Scope
    applications = models.ManyToManyField(
        "applications.Application",
        blank=True,
        help_text="Leave blank to include all applications"
    )
    departments = models.ManyToManyField(
        "employees.Department",
        blank=True,
        help_text="Leave blank to include all departments"
    )
    include_privileged_only = models.BooleanField(default=False)
    
    # Timeline
    scheduled_start = models.DateTimeField()
    scheduled_end = models.DateTimeField()
    actual_start = models.DateTimeField(null=True, blank=True)
    actual_end = models.DateTimeField(null=True, blank=True)
    
    # Reminders
    reminder_days = models.JSONField(
        default=list,
        help_text="Days before end to send reminders"
    )
    escalation_enabled = models.BooleanField(default=True)
    escalation_after_days = models.PositiveIntegerField(default=7)
    
    # Auto-revoke
    auto_revoke_uncertified = models.BooleanField(
        default=False,
        help_text="Automatically revoke access not certified"
    )
    
    # Owner
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_campaigns"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    history = HistoricalRecords()
    
    class Meta:
        verbose_name = "Certification Campaign"
        verbose_name_plural = "Certification Campaigns"
        ordering = ["-scheduled_start"]
    
    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"
    
    @property
    def is_overdue(self) -> bool:
        return self.status == self.Status.ACTIVE and timezone.now() > self.scheduled_end
    
    @property
    def completion_rate(self) -> float:
        total = self.certification_items.count()
        if total == 0:
            return 0.0
        completed = self.certification_items.exclude(
            status=CertificationItem.Status.PENDING
        ).count()
        return (completed / total) * 100
    
    def start(self):
        """Start the campaign."""
        if self.status not in [self.Status.DRAFT, self.Status.SCHEDULED]:
            raise ValueError("Can only start draft or scheduled campaigns")
        self.status = self.Status.ACTIVE
        self.actual_start = timezone.now()
        self.save()
    
    def complete(self):
        """Mark campaign as completed."""
        self.status = self.Status.COMPLETED
        self.actual_end = timezone.now()
        self.save()


class CertificationItem(models.Model):
    """
    Individual certification item within a campaign.
    
    One item per employee-entitlement combination to be reviewed.
    """
    
    class Status(models.TextChoices):
        PENDING = "pending", "Pending Review"
        CERTIFIED = "certified", "Certified"
        REVOKED = "revoked", "Revoked"
        DELEGATED = "delegated", "Delegated"
        ESCALATED = "escalated", "Escalated"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    campaign = models.ForeignKey(
        CertificationCampaign,
        on_delete=models.CASCADE,
        related_name="certification_items"
    )
    
    # What is being certified
    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="certification_items"
    )
    employee_entitlement = models.ForeignKey(
        "applications.EmployeeEntitlement",
        on_delete=models.CASCADE,
        related_name="certification_items"
    )
    
    # Reviewer
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="items_to_review"
    )
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    
    # Decision
    decision_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="certification_decisions"
    )
    decision_at = models.DateTimeField(null=True, blank=True)
    justification = models.TextField(blank=True)
    
    # Delegation
    delegated_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="delegated_certifications"
    )
    delegated_at = models.DateTimeField(null=True, blank=True)
    
    # Escalation
    escalated_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="escalated_certifications"
    )
    escalated_at = models.DateTimeField(null=True, blank=True)
    
    # Risk info at time of certification
    risk_score_at_review = models.PositiveIntegerField(default=0)
    sod_violations_at_review = models.JSONField(default=list, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    history = HistoricalRecords()
    
    class Meta:
        verbose_name = "Certification Item"
        verbose_name_plural = "Certification Items"
        ordering = ["campaign", "employee"]
        unique_together = ["campaign", "employee_entitlement"]
    
    def __str__(self):
        return f"{self.campaign.name} - {self.employee} - {self.employee_entitlement.entitlement}"
    
    def certify(self, reviewer, justification: str = None):
        """Certify this access."""
        self.status = self.Status.CERTIFIED
        self.decision_by = reviewer
        self.decision_at = timezone.now()
        if justification:
            self.justification = justification
        self.save()
        
        # Update the entitlement certification date
        self.employee_entitlement.last_certified_at = timezone.now()
        self.employee_entitlement.last_certified_by = reviewer
        self.employee_entitlement.save()
    
    def revoke(self, reviewer, justification: str):
        """Revoke this access."""
        self.status = self.Status.REVOKED
        self.decision_by = reviewer
        self.decision_at = timezone.now()
        self.justification = justification
        self.save()
        
        # Mark entitlement as inactive
        self.employee_entitlement.is_active = False
        self.employee_entitlement.save()
    
    def delegate(self, delegator, delegate_to):
        """Delegate certification to another reviewer."""
        self.status = self.Status.DELEGATED
        self.delegated_to = delegate_to
        self.delegated_at = timezone.now()
        self.reviewer = delegate_to
        self.save()
    
    def escalate(self, escalate_to):
        """Escalate to another reviewer."""
        self.status = self.Status.ESCALATED
        self.escalated_to = escalate_to
        self.escalated_at = timezone.now()
        self.reviewer = escalate_to
        self.save()
