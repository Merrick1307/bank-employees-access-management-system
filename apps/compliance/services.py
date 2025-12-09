"""Compliance services."""
import logging
from datetime import datetime
from typing import Optional

from django.db import models
from django.utils import timezone

from .models import SoDRule, SoDViolation, ComplianceReport
from apps.applications.models import EmployeeEntitlement
from apps.audit.models import AuditLog

logger = logging.getLogger(__name__)


class SoDCheckService:
    """Service for checking Segregation of Duties violations."""
    
    def check_all_employees(self) -> list[SoDViolation]:
        """
        Check all employees against all active SoD rules.
        
        Returns list of newly detected violations.
        """
        from apps.employees.models import Employee
        
        violations = []
        active_rules = SoDRule.objects.filter(status=SoDRule.Status.ACTIVE)
        active_employees = Employee.objects.filter(
            employment_status=Employee.EmploymentStatus.ACTIVE
        )
        
        for employee in active_employees:
            for rule in active_rules:
                if rule.check_violation(employee):
                    # Check if violation already exists
                    existing = SoDViolation.objects.filter(
                        rule=rule,
                        employee=employee,
                        status__in=[
                            SoDViolation.Status.OPEN,
                            SoDViolation.Status.UNDER_REVIEW,
                            SoDViolation.Status.ACCEPTED
                        ]
                    ).exists()
                    
                    if not existing:
                        violation = self._create_violation(rule, employee)
                        violations.append(violation)
        
        return violations
    
    def check_employee(self, employee) -> list[SoDViolation]:
        """Check single employee against all SoD rules."""
        violations = []
        active_rules = SoDRule.objects.filter(status=SoDRule.Status.ACTIVE)
        
        for rule in active_rules:
            if rule.check_violation(employee):
                existing = SoDViolation.objects.filter(
                    rule=rule,
                    employee=employee,
                    status__in=[
                        SoDViolation.Status.OPEN,
                        SoDViolation.Status.UNDER_REVIEW,
                        SoDViolation.Status.ACCEPTED
                    ]
                ).exists()
                
                if not existing:
                    violation = self._create_violation(rule, employee)
                    violations.append(violation)
        
        return violations
    
    def _create_violation(self, rule: SoDRule, employee) -> SoDViolation:
        """Create a new violation record."""
        violation = SoDViolation.objects.create(
            rule=rule,
            employee=employee,
            status=SoDViolation.Status.OPEN,
            detected_by="system"
        )
        
        # Get the conflicting entitlements
        employee_ents = EmployeeEntitlement.objects.filter(
            employee=employee,
            is_active=True
        )
        
        side_a_ids = set(rule.side_a_entitlements.values_list("id", flat=True))
        side_b_ids = set(rule.side_b_entitlements.values_list("id", flat=True))
        
        for emp_ent in employee_ents:
            if emp_ent.entitlement_id in side_a_ids:
                violation.side_a_entitlements.add(emp_ent)
            if emp_ent.entitlement_id in side_b_ids:
                violation.side_b_entitlements.add(emp_ent)
        
        # Log the violation
        AuditLog.log(
            AuditLog.EventType.SOD_VIOLATION_DETECTED,
            f"SoD violation detected: {rule.code} for {employee.email}",
            target=violation,
            tenant_id=employee.hex_tenant_id,
            metadata={
                "rule_code": rule.code,
                "severity": rule.severity,
                "employee_id": str(employee.id)
            }
        )
        
        # Send notifications if configured
        if rule.notify_on_violation:
            self._send_notifications(violation)
        
        return violation
    
    def _send_notifications(self, violation: SoDViolation):
        """Send notifications for new violation."""
        from django.core.mail import send_mail
        from django.conf import settings
        
        emails = violation.rule.notification_emails
        if not emails:
            return
        
        subject = f"[BEAMS] SoD Violation Detected: {violation.rule.code}"
        message = f"""
A new Segregation of Duties violation has been detected.

Rule: {violation.rule.code} - {violation.rule.name}
Severity: {violation.rule.severity}
Employee: {violation.employee.email}

Description: {violation.rule.description}

Please review this violation in BEAMS.
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=emails,
            fail_silently=True
        )


class ComplianceReportService:
    """Service for generating compliance reports."""
    
    def generate_report(
        self,
        report_type: str,
        user,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        application_ids: list = None,
        department_ids: list = None
    ) -> ComplianceReport:
        """Generate a compliance report."""
        
        # Parse dates
        from_date = None
        to_date = None
        if date_from:
            from_date = datetime.strptime(date_from, "%Y-%m-%d").date()
        if date_to:
            to_date = datetime.strptime(date_to, "%Y-%m-%d").date()
        
        # Generate report data based on type
        report_data = {}
        
        if report_type == ComplianceReport.ReportType.SOD:
            report_data = self._generate_sod_report()
        elif report_type == ComplianceReport.ReportType.ACCESS_REVIEW:
            report_data = self._generate_access_review_report()
        elif report_type == ComplianceReport.ReportType.PRIVILEGED:
            report_data = self._generate_privileged_access_report()
        elif report_type == ComplianceReport.ReportType.DORMANT:
            report_data = self._generate_dormant_access_report()
        else:
            report_data = {"error": "Unknown report type"}
        
        # Create report record
        report = ComplianceReport.objects.create(
            name=f"{report_type.upper()} Report - {timezone.now().date()}",
            report_type=report_type,
            date_from=from_date,
            date_to=to_date,
            generated_by=user,
            report_data=report_data
        )
        
        if application_ids:
            from apps.applications.models import Application
            apps = Application.objects.filter(id__in=application_ids)
            report.applications.set(apps)
        
        if department_ids:
            from apps.employees.models import Department
            depts = Department.objects.filter(id__in=department_ids)
            report.departments.set(depts)
        
        return report
    
    def _generate_sod_report(self) -> dict:
        """Generate SoD analysis report."""
        violations = SoDViolation.objects.select_related(
            "rule", "employee"
        ).order_by("-detected_at")
        
        by_severity = {}
        by_status = {}
        
        for v in violations:
            sev = v.rule.severity
            by_severity[sev] = by_severity.get(sev, 0) + 1
            by_status[v.status] = by_status.get(v.status, 0) + 1
        
        return {
            "total_violations": violations.count(),
            "by_severity": by_severity,
            "by_status": by_status,
            "open_violations": [
                {
                    "rule": v.rule.code,
                    "employee": v.employee.email,
                    "detected_at": str(v.detected_at),
                    "severity": v.rule.severity
                }
                for v in violations.filter(status=SoDViolation.Status.OPEN)[:50]
            ]
        }
    
    def _generate_access_review_report(self) -> dict:
        """Generate access review report."""
        from apps.certifications.models import CertificationCampaign, CertificationItem
        
        campaigns = CertificationCampaign.objects.prefetch_related(
            "certification_items"
        ).order_by("-scheduled_start")[:10]
        
        return {
            "campaigns": [
                {
                    "name": c.name,
                    "type": c.campaign_type,
                    "status": c.status,
                    "completion_rate": c.completion_rate,
                    "total_items": c.certification_items.count(),
                    "certified": c.certification_items.filter(
                        status=CertificationItem.Status.CERTIFIED
                    ).count(),
                    "revoked": c.certification_items.filter(
                        status=CertificationItem.Status.REVOKED
                    ).count()
                }
                for c in campaigns
            ]
        }
    
    def _generate_privileged_access_report(self) -> dict:
        """Generate privileged access report."""
        privileged = EmployeeEntitlement.objects.filter(
            is_active=True,
            entitlement__is_privileged=True
        ).select_related("employee", "entitlement", "entitlement__application")
        
        return {
            "total_privileged_assignments": privileged.count(),
            "by_application": self._group_by_app(privileged),
            "users_with_privileged_access": [
                {
                    "employee": pe.employee.email,
                    "entitlement": pe.entitlement.code,
                    "application": pe.entitlement.application.name,
                    "granted_at": str(pe.granted_at)
                }
                for pe in privileged[:100]
            ]
        }
    
    def _generate_dormant_access_report(self) -> dict:
        """Generate dormant access report."""
        from datetime import timedelta
        
        # Access not used in 90 days (would need usage tracking)
        # For now, show access without recent certification
        threshold = timezone.now() - timedelta(days=90)
        
        dormant = EmployeeEntitlement.objects.filter(
            is_active=True
        ).filter(
            models.Q(last_certified_at__lt=threshold) |
            models.Q(last_certified_at__isnull=True)
        ).select_related("employee", "entitlement")
        
        return {
            "total_dormant": dormant.count(),
            "dormant_access": [
                {
                    "employee": d.employee.email,
                    "entitlement": d.entitlement.code,
                    "granted_at": str(d.granted_at),
                    "last_certified": str(d.last_certified_at) if d.last_certified_at else None
                }
                for d in dormant[:100]
            ]
        }
    
    def _group_by_app(self, queryset) -> dict:
        """Group entitlements by application."""
        result = {}
        for item in queryset:
            app = item.entitlement.application.code
            result[app] = result.get(app, 0) + 1
        return result
