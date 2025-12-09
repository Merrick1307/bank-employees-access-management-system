"""Employees views."""
from django.db import models
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from apps.core.permissions import IsManager
from .models import Employee, Department, EmployeeGroup
from .serializers import (
    EmployeeListSerializer,
    EmployeeDetailSerializer,
    DepartmentSerializer,
    EmployeeGroupSerializer,
    DirectReportSerializer,
)


class EmployeeViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Employee directory.
    
    Endpoints:
    - GET /employees/ - List employees
    - GET /employees/{id}/ - Employee details
    - GET /employees/{id}/direct-reports/ - Get direct reports
    - GET /employees/search/ - Search employees
    """
    
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["department", "employment_status", "role"]
    search_fields = ["email", "first_name", "last_name", "employee_id"]
    
    def get_queryset(self):
        return Employee.objects.filter(
            employment_status=Employee.EmploymentStatus.ACTIVE
        ).select_related("department", "manager")
    
    def get_serializer_class(self):
        if self.action == "list":
            return EmployeeListSerializer
        return EmployeeDetailSerializer
    
    @action(detail=True, methods=["get"])
    def direct_reports(self, request, pk=None):
        """Get employee's direct reports."""
        employee = self.get_object()
        reports = employee.direct_reports.filter(
            employment_status=Employee.EmploymentStatus.ACTIVE
        )
        serializer = DirectReportSerializer(reports, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=["get"])
    def me(self, request):
        """Get current user's employee profile."""
        serializer = EmployeeDetailSerializer(request.user)
        return Response(serializer.data)
    
    @action(detail=False, methods=["get"])
    def my_team(self, request):
        """Get current user's direct reports."""
        reports = request.user.direct_reports.filter(
            employment_status=Employee.EmploymentStatus.ACTIVE
        )
        serializer = DirectReportSerializer(reports, many=True)
        return Response({
            "count": reports.count(),
            "direct_reports": serializer.data
        })
    
    @action(detail=False, methods=["get"])
    def search(self, request):
        """Search employees by name or email."""
        query = request.query_params.get("q", "")
        if len(query) < 2:
            return Response({"results": []})
        
        employees = self.get_queryset().filter(
            models.Q(email__icontains=query) |
            models.Q(first_name__icontains=query) |
            models.Q(last_name__icontains=query) |
            models.Q(employee_id__icontains=query)
        )[:20]
        
        serializer = EmployeeListSerializer(employees, many=True)
        return Response({"results": serializer.data})


class DepartmentViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Department directory.
    
    Endpoints:
    - GET /employees/departments/ - List departments
    - GET /employees/departments/{id}/ - Department details
    - GET /employees/departments/{id}/employees/ - Department employees
    """
    
    permission_classes = [IsAuthenticated]
    serializer_class = DepartmentSerializer
    
    def get_queryset(self):
        return Department.objects.filter(
            is_active=True
        ).select_related("parent", "manager")
    
    @action(detail=True, methods=["get"])
    def employees(self, request, pk=None):
        """Get employees in this department."""
        department = self.get_object()
        employees = department.employees.filter(
            employment_status=Employee.EmploymentStatus.ACTIVE
        )
        serializer = EmployeeListSerializer(employees, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=["get"])
    def hierarchy(self, request, pk=None):
        """Get department hierarchy."""
        department = self.get_object()
        hierarchy = department.get_hierarchy()
        serializer = DepartmentSerializer(hierarchy, many=True)
        return Response(serializer.data)


class EmployeeGroupViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Employee groups.
    
    Endpoints:
    - GET /employees/groups/ - List groups
    - GET /employees/groups/{id}/ - Group details
    - GET /employees/groups/{id}/members/ - Group members
    """
    
    permission_classes = [IsAuthenticated]
    serializer_class = EmployeeGroupSerializer
    
    def get_queryset(self):
        return EmployeeGroup.objects.filter(
            is_active=True
        ).select_related("owner", "auto_include_department")
    
    @action(detail=True, methods=["get"])
    def members(self, request, pk=None):
        """Get all members of this group."""
        group = self.get_object()
        members = group.get_all_members()
        serializer = EmployeeListSerializer(members, many=True)
        return Response(serializer.data)
