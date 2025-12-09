"""
HEX IAM Permission Classes for Django REST Framework.

These permission classes integrate with HEX IAM's FGA/RBA authorization.
"""
import logging
from functools import wraps
from typing import Callable

from rest_framework import permissions
from asgiref.sync import async_to_sync

from .hex_iam_client import hex_iam_client, Action

logger = logging.getLogger(__name__)


class HexIAMPermission(permissions.BasePermission):
    """
    Base permission class that checks HEX IAM authorization.
    
    Usage:
        class MyView(APIView):
            permission_classes = [HexIAMPermission]
            hex_resource = "loan_applications"
            hex_action = "read"
    """
    
    def has_permission(self, request, view) -> bool:
        # Get resource and action from view
        resource = getattr(view, "hex_resource", None)
        action = getattr(view, "hex_action", None)
        
        # Map HTTP methods to actions if not explicitly set
        if action is None:
            action = self._method_to_action(request.method)
        
        if not resource or not action:
            logger.warning(f"Missing hex_resource or hex_action on {view.__class__.__name__}")
            return False
        
        # Check permission locally first (fast path)
        token = getattr(request, "hex_token", None)
        if token:
            return hex_iam_client.check_permission_local(token, action, resource)
        
        return False
    
    def _method_to_action(self, method: str) -> str:
        """Map HTTP method to default action."""
        mapping = {
            "GET": "read",
            "HEAD": "read",
            "OPTIONS": "read",
            "POST": "write",
            "PUT": "write",
            "PATCH": "write",
            "DELETE": "delete",
        }
        return mapping.get(method, "read")


class HexIAMResourcePermission(permissions.BasePermission):
    """
    Permission class with explicit resource/action configuration.
    
    Usage:
        permission_classes = [HexIAMResourcePermission("documents", "read")]
    """
    
    def __init__(self, resource: str, action: str):
        self.resource = resource
        self.action = action
    
    def has_permission(self, request, view) -> bool:
        token = getattr(request, "hex_token", None)
        if not token:
            return False
        
        return hex_iam_client.check_permission_local(token, self.action, self.resource)


class IsResourceOwner(permissions.BasePermission):
    """
    Permission for resource ownership checks.
    
    Checks if the requesting user owns the resource (for employee self-service).
    """
    
    owner_field = "employee"
    
    def has_object_permission(self, request, view, obj) -> bool:
        owner_field = getattr(view, "owner_field", self.owner_field)
        owner = getattr(obj, owner_field, None)
        
        if owner is None:
            return False
        
        # Compare HEX user IDs
        token_data = getattr(request, "hex_token_data", None)
        if token_data:
            owner_id = getattr(owner, "hex_user_id", None)
            return owner_id == token_data.user_id
        
        return False


class IsManager(permissions.BasePermission):
    """
    Permission for manager-level access.
    
    Checks if user has 'approve' permission on the resource.
    """
    
    def has_permission(self, request, view) -> bool:
        resource = getattr(view, "hex_resource", "employees")
        token = getattr(request, "hex_token", None)
        
        if not token:
            return False
        
        # Managers need at least approve permission
        return hex_iam_client.check_permission_local(token, "approve", resource)


class IsSecurityAdmin(permissions.BasePermission):
    """
    Permission for security administrators.
    
    Checks if user has 'manage' permission on security resources.
    """
    
    def has_permission(self, request, view) -> bool:
        token = getattr(request, "hex_token", None)
        if not token:
            return False
        
        # Security admins need manage permission on policies
        return hex_iam_client.check_permission_local(token, "manage", "policies")


class IsComplianceOfficer(permissions.BasePermission):
    """
    Permission for compliance officers.
    
    Checks if user has 'read' + 'export' on audit resources.
    """
    
    def has_permission(self, request, view) -> bool:
        token = getattr(request, "hex_token", None)
        if not token:
            return False
        
        has_read = hex_iam_client.check_permission_local(token, "read", "audit_logs")
        has_export = hex_iam_client.check_permission_local(token, "export", "audit_logs")
        
        return has_read and has_export


class CanApproveAccessRequests(permissions.BasePermission):
    """Permission to approve access requests."""
    
    def has_permission(self, request, view) -> bool:
        token = getattr(request, "hex_token", None)
        if not token:
            return False
        
        return hex_iam_client.check_permission_local(token, "approve", "access_requests")


class CanCertifyAccess(permissions.BasePermission):
    """Permission to perform access certifications."""
    
    def has_permission(self, request, view) -> bool:
        token = getattr(request, "hex_token", None)
        if not token:
            return False
        
        return hex_iam_client.check_permission_local(token, "approve", "certifications")


def require_hex_permission(resource: str, action: str):
    """
    Decorator for view methods requiring specific HEX IAM permission.
    
    Usage:
        @require_hex_permission("loan_applications", "approve")
        def approve_loan(self, request, pk):
            ...
    """
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(self, request, *args, **kwargs):
            token = getattr(request, "hex_token", None)
            
            if not token:
                from rest_framework.response import Response
                from rest_framework import status
                return Response(
                    {"detail": "Authentication required"},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            if not hex_iam_client.check_permission_local(token, action, resource):
                from rest_framework.response import Response
                from rest_framework import status
                return Response(
                    {"detail": f"Permission denied: {action} on {resource}"},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            return func(self, request, *args, **kwargs)
        return wrapper
    return decorator


def require_hex_permission_async(resource: str, action: str):
    """
    Async decorator for view methods requiring specific HEX IAM permission.
    
    This version calls HEX IAM API for real-time authorization check.
    
    Usage:
        @require_hex_permission_async("transactions", "approve")
        async def approve_transaction(self, request, pk):
            ...
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(self, request, *args, **kwargs):
            token = getattr(request, "hex_token", None)
            
            if not token:
                from rest_framework.response import Response
                from rest_framework import status
                return Response(
                    {"detail": "Authentication required"},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            try:
                authorized = await hex_iam_client.authorize(token, action, resource)
                
                if not authorized:
                    from rest_framework.response import Response
                    from rest_framework import status
                    return Response(
                        {"detail": f"Permission denied: {action} on {resource}"},
                        status=status.HTTP_403_FORBIDDEN
                    )
                
                return await func(self, request, *args, **kwargs)
                
            except Exception as e:
                from rest_framework.response import Response
                from rest_framework import status
                logger.error(f"Authorization check failed: {e}")
                return Response(
                    {"detail": "Authorization service unavailable"},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE
                )
        return wrapper
    return decorator
