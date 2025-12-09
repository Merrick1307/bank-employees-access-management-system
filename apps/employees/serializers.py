"""Employees serializers."""
from rest_framework import serializers

from .models import Employee, Department, EmployeeGroup


class DepartmentSerializer(serializers.ModelSerializer):
    """Department details."""
    parent_name = serializers.CharField(source="parent.name", read_only=True)
    manager_email = serializers.EmailField(source="manager.email", read_only=True)
    employee_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Department
        fields = [
            "id", "code", "name", "parent", "parent_name",
            "manager_email", "cost_center", "employee_count", "is_active"
        ]
    
    def get_employee_count(self, obj):
        return obj.employees.filter(
            employment_status=Employee.EmploymentStatus.ACTIVE
        ).count()


class EmployeeListSerializer(serializers.ModelSerializer):
    """Employee list view."""
    department_name = serializers.CharField(source="department.name", read_only=True)
    manager_email = serializers.EmailField(source="manager.email", read_only=True)
    status_display = serializers.CharField(source="get_employment_status_display", read_only=True)
    
    class Meta:
        model = Employee
        fields = [
            "id", "employee_id", "email", "full_name",
            "department_name", "job_title", "role",
            "manager_email", "employment_status", "status_display",
            "is_manager"
        ]


class EmployeeDetailSerializer(serializers.ModelSerializer):
    """Employee detail view."""
    department = DepartmentSerializer(read_only=True)
    manager = EmployeeListSerializer(read_only=True)
    status_display = serializers.CharField(source="get_employment_status_display", read_only=True)
    direct_reports_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Employee
        fields = [
            "id", "hex_user_id", "hex_tenant_id",
            "employee_id", "email", "first_name", "middle_name", "last_name",
            "full_name", "department", "manager", "job_title", "role",
            "employment_status", "status_display",
            "hire_date", "termination_date",
            "branch_code", "location", "phone", "mobile",
            "is_manager", "direct_reports_count",
            "last_hr_sync", "created_at"
        ]
    
    def get_direct_reports_count(self, obj):
        return obj.direct_reports.filter(
            employment_status=Employee.EmploymentStatus.ACTIVE
        ).count()


class EmployeeGroupSerializer(serializers.ModelSerializer):
    """Employee group details."""
    owner_email = serializers.EmailField(source="owner.email", read_only=True)
    member_count = serializers.SerializerMethodField()
    
    class Meta:
        model = EmployeeGroup
        fields = [
            "id", "name", "description", "owner_email",
            "auto_include_department", "auto_include_role",
            "member_count", "is_active"
        ]
    
    def get_member_count(self, obj):
        return obj.get_all_members().count()


class DirectReportSerializer(serializers.ModelSerializer):
    """Direct report summary."""
    
    class Meta:
        model = Employee
        fields = [
            "id", "employee_id", "email", "full_name",
            "job_title", "employment_status"
        ]
