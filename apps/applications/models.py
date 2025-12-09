"""
Application models for BEAMS.

Represents banking systems and applications that require access management.
"""
import uuid
from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords


class Application(models.Model):
    """
    Banking application or system requiring access management.
    """
    
    class RiskLevel(models.TextChoices):
        LOW = "low", "Low Risk"
        MEDIUM = "medium", "Medium Risk"
        HIGH = "high", "High Risk"
        CRITICAL = "critical", "Critical"
    
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"
        DEPRECATED = "deprecated", "Deprecated"
        ONBOARDING = "onboarding", "Onboarding"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Basic info
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True)
    
    # HEX IAM mapping
    hex_resource_prefix = models.CharField(
        max_length=50,
        help_text="Resource prefix in HEX IAM (e.g., 'core_banking')"
    )
    
    # Classification
    risk_level = models.CharField(
        max_length=20,
        choices=RiskLevel.choices,
        default=RiskLevel.MEDIUM
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ONBOARDING
    )
    
    # Ownership
    business_owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="owned_applications"
    )
    technical_owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="technically_owned_applications"
    )
    
    # Compliance
    is_sox_relevant = models.BooleanField(default=False)
    is_pci_relevant = models.BooleanField(default=False)
    is_glba_relevant = models.BooleanField(default=False)
    data_classification = models.CharField(max_length=50, blank=True)
    
    # Approval workflow
    requires_manager_approval = models.BooleanField(default=True)
    requires_owner_approval = models.BooleanField(default=True)
    requires_security_approval = models.BooleanField(default=False)
    auto_approve_for_roles = models.JSONField(
        default=list,
        blank=True,
        help_text="List of roles that get auto-approved"
    )
    
    # Certification
    certification_frequency_days = models.PositiveIntegerField(
        default=90,
        help_text="Days between access certifications"
    )
    last_certification_date = models.DateField(null=True, blank=True)
    
    # Integration
    provisioning_method = models.CharField(
        max_length=50,
        default="hex_iam",
        help_text="How access is provisioned (hex_iam, manual, api, ldap)"
    )
    provisioning_config = models.JSONField(default=dict, blank=True)
    
    # Metadata
    url = models.URLField(blank=True)
    documentation_url = models.URLField(blank=True)
    support_contact = models.EmailField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    history = HistoricalRecords()
    
    class Meta:
        verbose_name = "Application"
        verbose_name_plural = "Applications"
        ordering = ["name"]
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class Entitlement(models.Model):
    """
    Specific access entitlement within an application.
    
    Maps to HEX IAM resources and actions.
    """
    
    class EntitlementType(models.TextChoices):
        ROLE = "role", "Role-Based"
        PERMISSION = "permission", "Permission-Based"
        GROUP = "group", "Group Membership"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="entitlements"
    )
    
    # Basic info
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50)
    description = models.TextField(blank=True)
    entitlement_type = models.CharField(
        max_length=20,
        choices=EntitlementType.choices,
        default=EntitlementType.ROLE
    )
    
    # HEX IAM mapping
    hex_resource = models.CharField(max_length=100)
    hex_actions = models.JSONField(
        default=list,
        help_text="List of actions: read, write, delete, approve, etc."
    )
    hex_conditions = models.JSONField(default=dict, blank=True)
    hex_policy_template = models.CharField(
        max_length=100,
        blank=True,
        help_text="Policy ID template for HEX IAM"
    )
    
    # Risk
    is_privileged = models.BooleanField(default=False)
    is_sensitive = models.BooleanField(default=False)
    risk_score = models.PositiveIntegerField(default=0)
    
    # SoD
    conflicts_with = models.ManyToManyField(
        "self",
        symmetrical=True,
        blank=True,
        help_text="Entitlements that conflict with this one (SoD)"
    )
    
    # Approval
    requires_additional_approval = models.BooleanField(default=False)
    additional_approvers = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="additional_approval_entitlements"
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    history = HistoricalRecords()
    
    class Meta:
        verbose_name = "Entitlement"
        verbose_name_plural = "Entitlements"
        ordering = ["application", "name"]
        unique_together = ["application", "code"]
    
    def __str__(self):
        return f"{self.application.code}:{self.code}"
    
    def get_hex_policy_id(self, employee) -> str:
        """Generate HEX IAM policy ID for this entitlement."""
        if self.hex_policy_template:
            return self.hex_policy_template.format(
                app=self.application.code,
                entitlement=self.code,
                user_id=employee.hex_user_id
            )
        return f"{self.application.code}_{self.code}"


class AccessPackage(models.Model):
    """
    Pre-defined bundle of entitlements for common access patterns.
    
    E.g., "Loan Officer Package" includes access to loan system, 
    customer records, and reporting.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    
    # Included entitlements
    entitlements = models.ManyToManyField(
        Entitlement,
        related_name="access_packages"
    )
    
    # Target audience
    recommended_for_roles = models.JSONField(
        default=list,
        help_text="Roles this package is recommended for"
    )
    recommended_for_departments = models.ManyToManyField(
        "employees.Department",
        blank=True,
        related_name="recommended_packages"
    )
    
    # Approval
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="owned_packages"
    )
    requires_approval = models.BooleanField(default=True)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    history = HistoricalRecords()
    
    class Meta:
        verbose_name = "Access Package"
        verbose_name_plural = "Access Packages"
        ordering = ["name"]
    
    def __str__(self):
        return self.name
    
    @property
    def total_entitlements(self) -> int:
        return self.entitlements.count()
    
    def check_sod_violations(self) -> list:
        """Check for SoD violations within the package."""
        violations = []
        entitlements = list(self.entitlements.all())
        
        for i, ent1 in enumerate(entitlements):
            for ent2 in entitlements[i+1:]:
                if ent1.conflicts_with.filter(pk=ent2.pk).exists():
                    violations.append((ent1, ent2))
        
        return violations


class EmployeeEntitlement(models.Model):
    """
    Track which entitlements an employee currently has.
    
    Represents the current state of access (provisioned in HEX IAM).
    """
    
    class Source(models.TextChoices):
        REQUEST = "request", "Access Request"
        BULK = "bulk", "Bulk Assignment"
        SYNC = "sync", "System Sync"
        MANUAL = "manual", "Manual Assignment"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="entitlements"
    )
    entitlement = models.ForeignKey(
        Entitlement,
        on_delete=models.CASCADE,
        related_name="employee_assignments"
    )
    
    # HEX IAM reference
    hex_policy_id = models.CharField(max_length=100)
    
    # Source tracking
    source = models.CharField(max_length=20, choices=Source.choices)
    access_request = models.ForeignKey(
        "access_requests.AccessRequest",
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    # Temporal
    granted_at = models.DateTimeField(auto_now_add=True)
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="granted_entitlements"
    )
    expires_at = models.DateTimeField(null=True, blank=True)
    
    # Certification
    last_certified_at = models.DateTimeField(null=True, blank=True)
    last_certified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="certified_entitlements"
    )
    
    is_active = models.BooleanField(default=True)
    
    history = HistoricalRecords()
    
    class Meta:
        verbose_name = "Employee Entitlement"
        verbose_name_plural = "Employee Entitlements"
        unique_together = ["employee", "entitlement"]
        ordering = ["-granted_at"]
    
    def __str__(self):
        return f"{self.employee} - {self.entitlement}"
    
    @property
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        from django.utils import timezone
        return self.expires_at < timezone.now()
