"""
Employee models for BEAMS.

Employees are synced from HR system and linked to HEX IAM users.
"""
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from simple_history.models import HistoricalRecords


class EmployeeManager(BaseUserManager):
    """Manager for Employee model."""
    
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, username=email, **extra_fields)
        if password:
            user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra_fields)


class Department(models.Model):
    """Bank department."""
    
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    parent = models.ForeignKey(
        "self", 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name="sub_departments"
    )
    manager = models.ForeignKey(
        "Employee",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_departments"
    )
    cost_center = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    history = HistoricalRecords()
    
    class Meta:
        verbose_name = "Department"
        verbose_name_plural = "Departments"
        ordering = ["name"]
    
    def __str__(self):
        return f"{self.code} - {self.name}"
    
    def get_hierarchy(self) -> list:
        """Get department hierarchy from root to self."""
        hierarchy = [self]
        current = self.parent
        while current:
            hierarchy.insert(0, current)
            current = current.parent
        return hierarchy


class Employee(AbstractUser):
    """
    Employee model - extends Django's AbstractUser.
    
    Linked to HEX IAM user via hex_user_id.
    Additional data synced from HR system.
    """
    
    class EmploymentStatus(models.TextChoices):
        ACTIVE = "active", "Active"
        ON_LEAVE = "on_leave", "On Leave"
        SUSPENDED = "suspended", "Suspended"
        TERMINATED = "terminated", "Terminated"
    
    # HEX IAM linkage
    hex_user_id = models.CharField(max_length=50, unique=True, db_index=True)
    hex_tenant_id = models.CharField(max_length=50, db_index=True)
    
    # HR data
    employee_id = models.CharField(max_length=20, unique=True, null=True, blank=True)
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True)
    
    # Organization
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employees"
    )
    manager = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="direct_reports"
    )
    job_title = models.CharField(max_length=100, blank=True)
    role = models.CharField(max_length=100, blank=True)
    
    # Employment details
    employment_status = models.CharField(
        max_length=20,
        choices=EmploymentStatus.choices,
        default=EmploymentStatus.ACTIVE
    )
    hire_date = models.DateField(null=True, blank=True)
    termination_date = models.DateField(null=True, blank=True)
    
    # Location
    branch_code = models.CharField(max_length=20, blank=True)
    location = models.CharField(max_length=100, blank=True)
    
    # Contact
    phone = models.CharField(max_length=20, blank=True)
    mobile = models.CharField(max_length=20, blank=True)
    
    # Metadata
    last_hr_sync = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    history = HistoricalRecords()
    objects = EmployeeManager()
    
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["hex_user_id", "hex_tenant_id"]
    
    class Meta:
        verbose_name = "Employee"
        verbose_name_plural = "Employees"
        ordering = ["last_name", "first_name"]
        indexes = [
            models.Index(fields=["hex_user_id"]),
            models.Index(fields=["hex_tenant_id"]),
            models.Index(fields=["employee_id"]),
            models.Index(fields=["department", "employment_status"]),
        ]
    
    def __str__(self):
        return f"{self.full_name} ({self.employee_id or self.email})"
    
    @property
    def full_name(self) -> str:
        """Get full name."""
        parts = [self.first_name, self.middle_name, self.last_name]
        return " ".join(p for p in parts if p)
    
    @property
    def is_manager(self) -> bool:
        """Check if employee has direct reports."""
        return self.direct_reports.filter(employment_status=self.EmploymentStatus.ACTIVE).exists()
    
    def get_reporting_chain(self) -> list:
        """Get management chain from self to top."""
        chain = []
        current = self.manager
        while current:
            chain.append(current)
            current = current.manager
        return chain
    
    def get_all_reports(self, include_indirect: bool = False) -> models.QuerySet:
        """Get all direct reports, optionally including indirect reports."""
        if not include_indirect:
            return self.direct_reports.filter(employment_status=self.EmploymentStatus.ACTIVE)
        
        # Recursive CTE would be more efficient for large hierarchies
        all_reports = set()
        queue = list(self.direct_reports.filter(employment_status=self.EmploymentStatus.ACTIVE))
        
        while queue:
            report = queue.pop(0)
            all_reports.add(report.pk)
            queue.extend(report.direct_reports.filter(employment_status=self.EmploymentStatus.ACTIVE))
        
        return Employee.objects.filter(pk__in=all_reports)


class EmployeeGroup(models.Model):
    """
    Group of employees for bulk access assignment.
    
    Can be based on role, department, project, etc.
    """
    
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    
    # Group membership
    members = models.ManyToManyField(
        Employee,
        related_name="employee_groups",
        blank=True
    )
    
    # Dynamic membership (optional)
    auto_include_department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="Auto-include all employees from this department"
    )
    auto_include_role = models.CharField(
        max_length=100,
        blank=True,
        help_text="Auto-include employees with this role"
    )
    
    owner = models.ForeignKey(
        Employee,
        on_delete=models.SET_NULL,
        null=True,
        related_name="owned_groups"
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    history = HistoricalRecords()
    
    class Meta:
        verbose_name = "Employee Group"
        verbose_name_plural = "Employee Groups"
        ordering = ["name"]
    
    def __str__(self):
        return self.name
    
    def get_all_members(self) -> models.QuerySet:
        """Get all members including auto-included employees."""
        member_ids = set(self.members.values_list("pk", flat=True))
        
        if self.auto_include_department:
            dept_employees = Employee.objects.filter(
                department=self.auto_include_department,
                employment_status=Employee.EmploymentStatus.ACTIVE
            ).values_list("pk", flat=True)
            member_ids.update(dept_employees)
        
        if self.auto_include_role:
            role_employees = Employee.objects.filter(
                role=self.auto_include_role,
                employment_status=Employee.EmploymentStatus.ACTIVE
            ).values_list("pk", flat=True)
            member_ids.update(role_employees)
        
        return Employee.objects.filter(pk__in=member_ids)
