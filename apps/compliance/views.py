"""Compliance views."""
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.core.permissions import IsSecurityAdmin, IsComplianceOfficer
from apps.audit.models import AuditLog
from .models import SoDRule, SoDViolation, ComplianceReport
from .serializers import (
    SoDRuleSerializer,
    SoDViolationListSerializer,
    SoDViolationDetailSerializer,
    RiskAcceptanceSerializer,
    RemediationPlanSerializer,
    ComplianceReportSerializer,
    ComplianceDashboardSerializer,
)


class SoDRuleViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Segregation of Duties rules.
    
    Endpoints:
    - GET /compliance/sod-rules/ - List all rules
    - GET /compliance/sod-rules/{id}/ - Rule details
    - POST /compliance/sod-rules/{id}/check-user/ - Check if user violates rule
    """
    
    permission_classes = [IsAuthenticated]
    serializer_class = SoDRuleSerializer
    
    def get_queryset(self):
        return SoDRule.objects.filter(
            status=SoDRule.Status.ACTIVE
        ).select_related("owner").prefetch_related(
            "side_a_entitlements", "side_b_entitlements"
        )
    
    @action(detail=True, methods=["post"])
    def check_user(self, request, pk=None):
        """Check if a user violates this rule."""
        rule = self.get_object()
        user_id = request.data.get("user_id")
        
        if not user_id:
            # Check current user
            user = request.user
        else:
            from apps.employees.models import Employee
            try:
                user = Employee.objects.get(id=user_id)
            except Employee.DoesNotExist:
                return Response(
                    {"error": "User not found"},
                    status=status.HTTP_404_NOT_FOUND
                )
        
        violates = rule.check_violation(user)
        
        return Response({
            "user_id": str(user.id),
            "rule_code": rule.code,
            "violates": violates
        })


class SoDViolationViewSet(viewsets.ModelViewSet):
    """
    SoD violations.
    
    Endpoints:
    - GET /compliance/violations/ - List violations
    - GET /compliance/violations/{id}/ - Violation details
    - POST /compliance/violations/{id}/accept-risk/ - Accept risk
    - POST /compliance/violations/{id}/set-remediation/ - Set remediation plan
    - POST /compliance/violations/{id}/remediate/ - Mark as remediated
    """
    
    permission_classes = [IsAuthenticated, IsSecurityAdmin]
    
    def get_queryset(self):
        return SoDViolation.objects.select_related(
            "rule", "employee", "risk_accepted_by", "remediated_by"
        ).order_by("-detected_at")
    
    def get_serializer_class(self):
        if self.action == "list":
            return SoDViolationListSerializer
        return SoDViolationDetailSerializer
    
    @action(detail=False, methods=["get"])
    def open(self, request):
        """Get only open violations."""
        violations = self.get_queryset().filter(
            status__in=[SoDViolation.Status.OPEN, SoDViolation.Status.UNDER_REVIEW]
        )
        serializer = SoDViolationListSerializer(violations, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=["post"])
    def accept_risk(self, request, pk=None):
        """Accept risk for this violation."""
        violation = self.get_object()
        serializer = RiskAcceptanceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        violation.accept_risk(
            request.user,
            serializer.validated_data["justification"],
            serializer.validated_data.get("expires_at")
        )
        
        AuditLog.log(
            AuditLog.EventType.SOD_RISK_ACCEPTED,
            f"SoD risk accepted: {violation.rule.code} for {violation.employee.email}",
            actor=request.user,
            target=violation,
            request=request
        )
        
        return Response(SoDViolationDetailSerializer(violation).data)
    
    @action(detail=True, methods=["post"])
    def set_remediation(self, request, pk=None):
        """Set remediation plan."""
        violation = self.get_object()
        serializer = RemediationPlanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        violation.status = SoDViolation.Status.UNDER_REVIEW
        violation.remediation_plan = serializer.validated_data["plan"]
        violation.remediation_due_date = serializer.validated_data["due_date"]
        violation.save()
        
        return Response(SoDViolationDetailSerializer(violation).data)
    
    @action(detail=True, methods=["post"])
    def remediate(self, request, pk=None):
        """Mark violation as remediated."""
        violation = self.get_object()
        
        # Verify the violation is actually remediated
        if violation.rule.check_violation(violation.employee):
            return Response(
                {"error": "Violation still exists - access conflict not resolved"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        violation.remediate(request.user)
        
        AuditLog.log(
            AuditLog.EventType.SOD_REMEDIATED,
            f"SoD violation remediated: {violation.rule.code}",
            actor=request.user,
            target=violation,
            request=request
        )
        
        return Response({"message": "Violation remediated"})


class ComplianceReportViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Compliance reports.
    
    Endpoints:
    - GET /compliance/reports/ - List reports
    - GET /compliance/reports/{id}/ - Report details
    - POST /compliance/reports/generate/ - Generate new report
    """
    
    permission_classes = [IsAuthenticated, IsComplianceOfficer]
    serializer_class = ComplianceReportSerializer
    
    def get_queryset(self):
        return ComplianceReport.objects.select_related(
            "generated_by"
        ).order_by("-generated_at")
    
    @action(detail=False, methods=["post"])
    def generate(self, request):
        """Generate a new compliance report."""
        from .services import ComplianceReportService
        
        report_type = request.data.get("report_type")
        if not report_type:
            return Response(
                {"error": "report_type required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            service = ComplianceReportService()
            report = service.generate_report(
                report_type=report_type,
                user=request.user,
                date_from=request.data.get("date_from"),
                date_to=request.data.get("date_to"),
                application_ids=request.data.get("application_ids", []),
                department_ids=request.data.get("department_ids", [])
            )
            
            return Response(
                ComplianceReportSerializer(report).data,
                status=status.HTTP_201_CREATED
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ComplianceDashboardViewSet(viewsets.ViewSet):
    """
    Compliance dashboard.
    
    Endpoints:
    - GET /compliance/dashboard/ - Get dashboard summary
    """
    
    permission_classes = [IsAuthenticated, IsComplianceOfficer]
    
    def list(self, request):
        """Get compliance dashboard summary."""
        from apps.certifications.models import CertificationCampaign, CertificationItem
        
        now = timezone.now()
        
        # SoD stats
        total_rules = SoDRule.objects.filter(status=SoDRule.Status.ACTIVE).count()
        active_violations = SoDViolation.objects.filter(
            status__in=[SoDViolation.Status.OPEN, SoDViolation.Status.UNDER_REVIEW]
        ).count()
        risk_accepted = SoDViolation.objects.filter(
            status=SoDViolation.Status.ACCEPTED,
            risk_acceptance_expires__gt=now
        ).count()
        
        # Certification stats
        active_campaigns = CertificationCampaign.objects.filter(
            status__in=[
                CertificationCampaign.Status.ACTIVE,
                CertificationCampaign.Status.IN_PROGRESS
            ]
        )
        pending_certs = CertificationItem.objects.filter(
            campaign__in=active_campaigns,
            status=CertificationItem.Status.PENDING
        ).count()
        overdue_certs = CertificationItem.objects.filter(
            campaign__in=active_campaigns,
            campaign__scheduled_end__lt=now,
            status=CertificationItem.Status.PENDING
        ).count()
        
        # Recent violations
        recent = SoDViolation.objects.filter(
            status__in=[SoDViolation.Status.OPEN, SoDViolation.Status.UNDER_REVIEW]
        ).select_related("rule", "employee")[:10]
        
        data = {
            "total_sod_rules": total_rules,
            "active_violations": active_violations,
            "pending_certifications": pending_certs,
            "overdue_certifications": overdue_certs,
            "risk_accepted_violations": risk_accepted,
            "recent_violations": SoDViolationListSerializer(recent, many=True).data
        }
        
        return Response(data)
