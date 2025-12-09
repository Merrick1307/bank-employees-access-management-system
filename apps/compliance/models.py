"""
Compliance models for BEAMS.

Handles Segregation of Duties (SoD) rules and compliance tracking.
"""
import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords


class SoDRule(models.Model):
    """
    Segregation of Duties rule.
    
    Defines conflicting access combinations that should not be held
    by the same employee.
    """
    
    class RuleType(models.TextChoices):
        ENTITLEMENT = "entitlement", "Entitlement Conflict"
        ROLE = "role", "Role Conflict"
        APPLICATION = "application", "Cross-Application Conflict"
    
    class Severity(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"
    
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"
        DRAFT = "draft", "Draft"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Rule info
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField()
    rule_type = models.CharField(
        max_length=20,
        choices=RuleType.choices,
        default=RuleType.ENTITLEMENT
    )
    
    severity = models.CharField(
        max_length=20,
        choices=Severity.choices,
        default=Severity.HIGH
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )
    
    # Conflicting sides
    # Side A
    side_a_entitlements = models.ManyToManyField(
        "applications.Entitlement",
        related_name="sod_rules_side_a",
        blank=True
    )
    side_a_applications = models.ManyToManyField(
        "applications.Application",
        related_name="sod_rules_side_a",
        blank=True
    )
    side_a_roles = models.JSONField(
        default=list,
        blank=True,
        help_text="List of role names"
    )
    side_a_description = models.CharField(max_length=200)
    
    # Side B
    side_b_entitlements = models.ManyToManyField(
        "applications.Entitlement",
        related_name="sod_rules_side_b",
        blank=True
    )
    side_b_applications = models.ManyToManyField(
        "applications.Application",
        related_name="sod_rules_side_b",
        blank=True
    )
    side_b_roles = models.JSONField(
        default=list,
        blank=True,
        help_text="List of role names"
    )
    side_b_description = models.CharField(max_length=200)
    
    # Compliance
    regulatory_reference = models.CharField(
        max_length=100,
        blank=True,
        help_text="SOX, PCI-DSS, etc."
    )
    control_id = models.CharField(max_length=50, blank=True)
    
    # Actions
    block_request = models.BooleanField(
        default=False,
        help_text="Block access requests that violate this rule"
    )
    require_approval = models.BooleanField(
        default=True,
        help_text="Require additional approval for violations"
    )
    notify_on_violation = models.BooleanField(default=True)
    notification_emails = models.JSONField(default=list, blank=True)
    
    # Ownership
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="owned_sod_rules"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    history = HistoricalRecords()
    
    class Meta:
        verbose_name = "SoD Rule"
        verbose_name_plural = "SoD Rules"
        ordering = ["-severity", "name"]
    
    def __str__(self):
        return f"{self.code}: {self.name}"
    
    def check_violation(self, employee) -> bool:
        """Check if employee violates this rule."""
        from apps.applications.models import EmployeeEntitlement
        
        employee_entitlements = EmployeeEntitlement.objects.filter(
            employee=employee,
            is_active=True
        ).select_related("entitlement")
        
        ent_ids = set(ee.entitlement_id for ee in employee_entitlements)
        
        # Check entitlement conflicts
        side_a_ents = set(self.side_a_entitlements.values_list("id", flat=True))
        side_b_ents = set(self.side_b_entitlements.values_list("id", flat=True))
        
        has_side_a = bool(ent_ids & side_a_ents)
        has_side_b = bool(ent_ids & side_b_ents)
        
        if has_side_a and has_side_b:
            return True
        
        # Check role conflicts
        if self.side_a_roles and self.side_b_roles:
            if employee.role in self.side_a_roles and employee.role in self.side_b_roles:
                return True
        
        return False


class SoDViolation(models.Model):
    """
    Record of an SoD violation.
    
    Created when an employee has conflicting access.
    """
    
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        UNDER_REVIEW = "under_review", "Under Review"
        ACCEPTED = "accepted", "Risk Accepted"
        REMEDIATED = "remediated", "Remediated"
        CLOSED = "closed", "Closed"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    rule = models.ForeignKey(
        SoDRule,
        on_delete=models.PROTECT,
        related_name="violations"
    )
    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sod_violations"
    )
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN
    )
    
    # Violating access
    side_a_entitlements = models.ManyToManyField(
        "applications.EmployeeEntitlement",
        related_name="violations_as_side_a"
    )
    side_b_entitlements = models.ManyToManyField(
        "applications.EmployeeEntitlement",
        related_name="violations_as_side_b"
    )
    
    # Detection
    detected_at = models.DateTimeField(auto_now_add=True)
    detected_by = models.CharField(
        max_length=50,
        help_text="system, certification, request, etc."
    )
    access_request = models.ForeignKey(
        "access_requests.AccessRequest",
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    # Risk acceptance
    risk_accepted = models.BooleanField(default=False)
    risk_accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="accepted_violations"
    )
    risk_accepted_at = models.DateTimeField(null=True, blank=True)
    risk_acceptance_justification = models.TextField(blank=True)
    risk_acceptance_expires = models.DateTimeField(null=True, blank=True)
    
    # Remediation
    remediation_plan = models.TextField(blank=True)
    remediation_due_date = models.DateField(null=True, blank=True)
    remediated_at = models.DateTimeField(null=True, blank=True)
    remediated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="remediated_violations"
    )
    
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    history = HistoricalRecords()
    
    class Meta:
        verbose_name = "SoD Violation"
        verbose_name_plural = "SoD Violations"
        ordering = ["-detected_at"]
    
    def __str__(self):
        return f"{self.rule.code} - {self.employee}"
    
    def accept_risk(self, acceptor, justification: str, expires_at=None):
        """Accept the risk of this violation."""
        self.status = self.Status.ACCEPTED
        self.risk_accepted = True
        self.risk_accepted_by = acceptor
        self.risk_accepted_at = timezone.now()
        self.risk_acceptance_justification = justification
        self.risk_acceptance_expires = expires_at
        self.save()
    
    def remediate(self, remediator):
        """Mark violation as remediated."""
        self.status = self.Status.REMEDIATED
        self.remediated_at = timezone.now()
        self.remediated_by = remediator
        self.save()


class ComplianceReport(models.Model):
    """
    Generated compliance report.
    """
    
    class ReportType(models.TextChoices):
        SOX = "sox", "SOX Compliance"
        PCI = "pci", "PCI-DSS Compliance"
        ACCESS_REVIEW = "access_review", "Access Review"
        SOD = "sod", "SoD Analysis"
        PRIVILEGED = "privileged", "Privileged Access"
        ORPHAN = "orphan", "Orphaned Accounts"
        DORMANT = "dormant", "Dormant Access"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=200)
    report_type = models.CharField(max_length=20, choices=ReportType.choices)
    description = models.TextField(blank=True)
    
    # Scope
    applications = models.ManyToManyField(
        "applications.Application",
        blank=True
    )
    departments = models.ManyToManyField(
        "employees.Department",
        blank=True
    )
    date_from = models.DateField(null=True, blank=True)
    date_to = models.DateField(null=True, blank=True)
    
    # Generation
    generated_at = models.DateTimeField(auto_now_add=True)
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True
    )
    
    # Output
    report_data = models.JSONField(default=dict)
    file = models.FileField(
        upload_to="compliance_reports/%Y/%m/",
        null=True,
        blank=True
    )
    
    class Meta:
        verbose_name = "Compliance Report"
        verbose_name_plural = "Compliance Reports"
        ordering = ["-generated_at"]
    
    def __str__(self):
        return f"{self.name} - {self.generated_at.date()}"
