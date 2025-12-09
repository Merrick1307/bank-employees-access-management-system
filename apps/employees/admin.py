"""Employee admin configuration."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from simple_history.admin import SimpleHistoryAdmin

from .models import Employee, Department, EmployeeGroup


@admin.register(Department)
class DepartmentAdmin(SimpleHistoryAdmin):
    list_display = ["code", "name", "parent", "manager", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["code", "name"]
    autocomplete_fields = ["parent", "manager"]


@admin.register(Employee)
class EmployeeAdmin(UserAdmin, SimpleHistoryAdmin):
    list_display = [
        "email", "employee_id", "full_name", "department", 
        "job_title", "employment_status", "is_active"
    ]
    list_filter = ["employment_status", "department", "is_active", "is_staff"]
    search_fields = ["email", "employee_id", "first_name", "last_name"]
    autocomplete_fields = ["department", "manager"]
    readonly_fields = ["hex_user_id", "hex_tenant_id", "last_hr_sync"]
    
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("HEX IAM", {"fields": ("hex_user_id", "hex_tenant_id")}),
        ("Personal Info", {"fields": ("employee_id", "first_name", "middle_name", "last_name")}),
        ("Organization", {"fields": ("department", "manager", "job_title", "role")}),
        ("Employment", {"fields": ("employment_status", "hire_date", "termination_date")}),
        ("Location", {"fields": ("branch_code", "location")}),
        ("Contact", {"fields": ("phone", "mobile")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "last_hr_sync", "date_joined")}),
    )
    
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "hex_user_id", "hex_tenant_id", "password1", "password2"),
        }),
    )
    
    ordering = ["last_name", "first_name"]


@admin.register(EmployeeGroup)
class EmployeeGroupAdmin(SimpleHistoryAdmin):
    list_display = ["name", "owner", "is_active", "member_count"]
    list_filter = ["is_active"]
    search_fields = ["name", "description"]
    filter_horizontal = ["members"]
    autocomplete_fields = ["owner", "auto_include_department"]
    
    def member_count(self, obj):
        return obj.get_all_members().count()
    member_count.short_description = "Members"
