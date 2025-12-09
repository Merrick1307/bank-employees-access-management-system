"""
Core Celery tasks for BEAMS.
"""
import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task
def check_sod_violations():
    """
    Periodic task to check all employees for SoD violations.
    
    Should be scheduled to run daily.
    """
    from apps.compliance.services import SoDCheckService
    
    logger.info("Starting SoD violation check")
    
    service = SoDCheckService()
    violations = service.check_all_employees()
    
    logger.info(f"SoD check complete. Found {len(violations)} new violations.")
    
    return {"new_violations": len(violations)}


@shared_task
def cleanup_expired_risk_acceptances():
    """
    Periodic task to reopen violations with expired risk acceptance.
    
    Should be scheduled to run daily.
    """
    from django.utils import timezone
    from apps.compliance.models import SoDViolation
    
    expired = SoDViolation.objects.filter(
        status=SoDViolation.Status.ACCEPTED,
        risk_acceptance_expires__lte=timezone.now()
    )
    
    count = 0
    for violation in expired:
        violation.status = SoDViolation.Status.OPEN
        violation.risk_accepted = False
        violation.save()
        count += 1
        
        logger.info(f"Reopened violation {violation.id} - risk acceptance expired")
    
    return {"reopened_violations": count}


@shared_task
def sync_employees_from_hr():
    """
    Periodic task to sync employee data from HR system.
    
    Should be scheduled to run daily or on HR system webhook.
    """
    # This would integrate with the bank's HR system
    # For now, it's a placeholder
    logger.info("Employee sync task - not implemented")
    return {"synced": 0}


@shared_task
def generate_daily_compliance_summary():
    """
    Generate daily compliance summary report.
    
    Should be scheduled to run daily at end of business.
    """
    from apps.compliance.services import ComplianceReportService
    from apps.employees.models import Employee
    
    # Get a system user for report generation
    system_user = Employee.objects.filter(is_superuser=True).first()
    
    if not system_user:
        logger.warning("No system user found for daily report")
        return {"error": "No system user"}
    
    service = ComplianceReportService()
    
    # Generate SoD report
    sod_report = service.generate_report(
        report_type="sod",
        user=system_user
    )
    
    logger.info(f"Generated daily SoD report: {sod_report.id}")
    
    return {"report_id": str(sod_report.id)}


@shared_task
def send_certification_reminders():
    """
    Send reminders for pending certification items.
    
    Should be scheduled to run daily.
    """
    from django.core.mail import send_mail
    from django.conf import settings
    from django.utils import timezone
    from datetime import timedelta
    from apps.certifications.models import CertificationCampaign, CertificationItem
    
    now = timezone.now()
    
    # Find active campaigns
    active_campaigns = CertificationCampaign.objects.filter(
        status__in=[
            CertificationCampaign.Status.ACTIVE,
            CertificationCampaign.Status.IN_PROGRESS
        ]
    )
    
    reminders_sent = 0
    
    for campaign in active_campaigns:
        # Check if we should send reminders based on campaign settings
        days_until_end = (campaign.scheduled_end - now).days
        
        if days_until_end in campaign.reminder_days:
            # Find pending items and their reviewers
            pending_items = campaign.certification_items.filter(
                status=CertificationItem.Status.PENDING
            ).select_related("reviewer")
            
            # Group by reviewer
            reviewers = {}
            for item in pending_items:
                if item.reviewer:
                    if item.reviewer.email not in reviewers:
                        reviewers[item.reviewer.email] = 0
                    reviewers[item.reviewer.email] += 1
            
            # Send reminders
            for email, count in reviewers.items():
                subject = f"[BEAMS] Certification Reminder: {campaign.name}"
                message = f"""
This is a reminder that you have {count} pending certification items.

Campaign: {campaign.name}
Due Date: {campaign.scheduled_end}
Days Remaining: {days_until_end}

Please log in to BEAMS to complete your certifications.
                """
                
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[email],
                    fail_silently=True
                )
                reminders_sent += 1
    
    return {"reminders_sent": reminders_sent}


@shared_task
def auto_complete_certification_campaigns():
    """
    Auto-complete certification campaigns that are past due.
    
    Should be scheduled to run daily.
    """
    from django.utils import timezone
    from apps.certifications.models import CertificationCampaign, CertificationItem
    from apps.access_requests.tasks import get_service_account_token
    from apps.access_requests.services import ProvisioningService
    
    now = timezone.now()
    
    overdue_campaigns = CertificationCampaign.objects.filter(
        status__in=[
            CertificationCampaign.Status.ACTIVE,
            CertificationCampaign.Status.IN_PROGRESS
        ],
        scheduled_end__lt=now
    )
    
    for campaign in overdue_campaigns:
        if campaign.auto_revoke_uncertified:
            # Revoke all uncertified access
            pending_items = campaign.certification_items.filter(
                status=CertificationItem.Status.PENDING
            )
            
            try:
                admin_token = get_service_account_token()
                service = ProvisioningService()
                
                for item in pending_items:
                    item.status = CertificationItem.Status.REVOKED
                    item.justification = "Auto-revoked - certification not completed"
                    item.save()
                    
                    # Deprovision
                    service.deprovision(
                        item.employee,
                        item.employee_entitlement.entitlement,
                        admin_token,
                        reason="certification_auto_revoke"
                    )
                    
            except Exception as e:
                logger.error(f"Error auto-revoking for campaign {campaign.id}: {e}")
        
        # Complete the campaign
        campaign.complete()
        logger.info(f"Auto-completed campaign {campaign.id}")
    
    return {"completed_campaigns": overdue_campaigns.count()}
