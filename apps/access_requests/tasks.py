"""
Celery tasks for Access Requests.
"""
import logging
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def provision_access_task(self, access_request_id: str):
    """
    Provision access to HEX IAM.
    
    Called after request is fully approved.
    """
    from .models import AccessRequest
    from .services import ProvisioningService
    
    try:
        access_request = AccessRequest.objects.get(id=access_request_id)
        
        if access_request.status != AccessRequest.Status.PROVISIONING:
            logger.warning(f"Request {access_request_id} not in provisioning status")
            return
        
        # Get admin token for provisioning
        # In production, this should use a service account
        admin_token = get_service_account_token()
        
        service = ProvisioningService()
        success = service.provision(access_request, admin_token)
        
        if success:
            access_request.status = AccessRequest.Status.PROVISIONED
            access_request.provisioned_at = timezone.now()
            
            # Set expiration if temporary
            if access_request.requested_end_date:
                access_request.expires_at = access_request.requested_end_date
            
            access_request.save()
            
            # Notify requester
            send_provisioning_complete_notification.delay(
                access_request_id,
                access_request.requester.email
            )
            
            logger.info(f"Successfully provisioned {access_request_id}")
        else:
            access_request.status = AccessRequest.Status.FAILED
            access_request.save()
            
            # Notify admin of failure
            send_provisioning_failed_notification.delay(access_request_id)
            
            logger.error(f"Provisioning failed for {access_request_id}")
            
    except AccessRequest.DoesNotExist:
        logger.error(f"Access request {access_request_id} not found")
    except Exception as e:
        logger.exception(f"Error provisioning {access_request_id}: {e}")
        raise self.retry(exc=e, countdown=60)


@shared_task
def send_approval_notification_task(
    access_request_id: str,
    step_id: str,
    approver_email: str
):
    """Send approval notification email."""
    from .models import AccessRequest
    
    try:
        access_request = AccessRequest.objects.get(id=access_request_id)
        
        subject = f"[BEAMS] Access Request Pending Approval: {access_request.request_number}"
        message = f"""
You have a pending access request to approve.

Request Number: {access_request.request_number}
Requester: {access_request.requester.email}
Application: {access_request.application.name}
Resource: {access_request.requested_resource}
Actions: {', '.join(access_request.requested_actions)}

Business Justification:
{access_request.business_justification}

Please log in to BEAMS to approve or reject this request.
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[approver_email],
            fail_silently=True
        )
        
        logger.info(f"Sent approval notification to {approver_email}")
        
    except Exception as e:
        logger.error(f"Failed to send approval notification: {e}")


@shared_task
def send_rejection_notification_task(
    access_request_id: str,
    requester_email: str,
    reason: str
):
    """Send rejection notification email."""
    from .models import AccessRequest
    
    try:
        access_request = AccessRequest.objects.get(id=access_request_id)
        
        subject = f"[BEAMS] Access Request Rejected: {access_request.request_number}"
        message = f"""
Your access request has been rejected.

Request Number: {access_request.request_number}
Application: {access_request.application.name}

Rejection Reason:
{reason}

If you believe this was in error, please contact your manager or IT support.
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[requester_email],
            fail_silently=True
        )
        
    except Exception as e:
        logger.error(f"Failed to send rejection notification: {e}")


@shared_task
def send_provisioning_complete_notification(
    access_request_id: str,
    requester_email: str
):
    """Send notification that access has been provisioned."""
    from .models import AccessRequest
    
    try:
        access_request = AccessRequest.objects.get(id=access_request_id)
        
        subject = f"[BEAMS] Access Granted: {access_request.request_number}"
        message = f"""
Your access request has been approved and provisioned.

Request Number: {access_request.request_number}
Application: {access_request.application.name}
Resource: {access_request.requested_resource}

You now have access to the requested resources.

{"Note: This is temporary access that expires on " + str(access_request.expires_at) if access_request.expires_at else ""}
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[requester_email],
            fail_silently=True
        )
        
    except Exception as e:
        logger.error(f"Failed to send provisioning notification: {e}")


@shared_task
def send_provisioning_failed_notification(access_request_id: str):
    """Send notification that provisioning failed."""
    logger.warning(f"Provisioning failed for {access_request_id} - admin notification needed")


@shared_task
def check_expired_access():
    """
    Periodic task to check and revoke expired access.
    
    Should be scheduled to run hourly.
    """
    from .models import AccessRequest
    from .services import ProvisioningService
    from apps.applications.models import EmployeeEntitlement
    
    now = timezone.now()
    
    # Find expired entitlements
    expired = EmployeeEntitlement.objects.filter(
        is_active=True,
        expires_at__lte=now
    ).select_related("employee", "entitlement")
    
    admin_token = get_service_account_token()
    service = ProvisioningService()
    
    for emp_ent in expired:
        logger.info(f"Revoking expired access: {emp_ent}")
        service.deprovision(
            emp_ent.employee,
            emp_ent.entitlement,
            admin_token,
            reason="expired"
        )


@shared_task
def escalate_overdue_approvals():
    """
    Periodic task to escalate overdue approval steps.
    
    Should be scheduled to run every 4 hours.
    """
    from .models import ApprovalStep
    
    now = timezone.now()
    
    # Find overdue pending steps
    overdue_steps = ApprovalStep.objects.filter(
        status=ApprovalStep.Status.PENDING,
        due_date__lte=now
    ).select_related("access_request", "assigned_to")
    
    for step in overdue_steps:
        # Escalate to manager's manager or app owner
        escalate_to = None
        
        if step.assigned_to and step.assigned_to.manager:
            escalate_to = step.assigned_to.manager
        elif step.access_request.application.business_owner:
            escalate_to = step.access_request.application.business_owner
        
        if escalate_to and escalate_to != step.assigned_to:
            step.escalate(escalate_to)
            
            send_approval_notification_task.delay(
                str(step.access_request.id),
                str(step.id),
                escalate_to.email
            )
            
            logger.info(f"Escalated step {step.id} to {escalate_to.email}")


@shared_task
def send_approval_reminders():
    """
    Periodic task to send reminders for pending approvals.
    
    Should be scheduled to run daily.
    """
    from .models import ApprovalStep
    from datetime import timedelta
    
    now = timezone.now()
    reminder_threshold = now + timedelta(days=1)  # Due in 24 hours
    
    # Find steps due soon that haven't had reminder sent
    due_soon = ApprovalStep.objects.filter(
        status=ApprovalStep.Status.PENDING,
        due_date__lte=reminder_threshold,
        due_date__gt=now,
        reminder_sent=False
    ).select_related("assigned_to", "access_request")
    
    for step in due_soon:
        if step.assigned_to:
            subject = f"[BEAMS] Reminder: Approval Due Soon - {step.access_request.request_number}"
            message = f"""
This is a reminder that you have a pending approval that is due soon.

Request Number: {step.access_request.request_number}
Due Date: {step.due_date}

Please log in to BEAMS to take action.
            """
            
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[step.assigned_to.email],
                fail_silently=True
            )
            
            step.reminder_sent = True
            step.save()


def get_service_account_token() -> str:
    """
    Get service account token for provisioning.
    
    In production, this should authenticate with HEX IAM using
    service account credentials and cache the token.
    """
    from django.core.cache import cache
    from asgiref.sync import async_to_sync
    from apps.core.hex_iam_client import hex_iam_client
    
    cache_key = "beams_service_account_token"
    token = cache.get(cache_key)
    
    if token:
        # Check if token is still valid
        if not hex_iam_client.is_token_expired(token):
            return token
    
    # Get new token
    # In production, use service account credentials from settings
    service_email = settings.HEX_IAM.get("SERVICE_ACCOUNT_EMAIL")
    service_password = settings.HEX_IAM.get("SERVICE_ACCOUNT_PASSWORD")
    tenant_id = settings.HEX_IAM.get("TENANT_ID")
    
    if not all([service_email, service_password, tenant_id]):
        raise ValueError("Service account credentials not configured")
    
    tokens = async_to_sync(hex_iam_client.login)(
        email=service_email,
        password=service_password,
        tenant_id=tenant_id
    )
    
    token = tokens.get("access_token")
    
    # Cache for 14 minutes (token expires in 15)
    cache.set(cache_key, token, 60 * 14)
    
    return token
