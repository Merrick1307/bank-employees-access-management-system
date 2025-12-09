"""
HEX IAM Authentication for Django REST Framework.

This module provides DRF authentication backends that integrate with HEX IAM.
"""
import logging
from typing import Optional, Tuple

from django.contrib.auth import get_user_model
from rest_framework import authentication, exceptions

from .hex_iam_client import hex_iam_client, TokenData, HexIAMAuthenticationError

logger = logging.getLogger(__name__)
Employee = get_user_model()


class HexIAMAuthentication(authentication.BaseAuthentication):
    """
    DRF Authentication class for HEX IAM JWT tokens.
    
    Validates the JWT token from HEX IAM and returns the associated
    Django user (Employee) instance.
    """
    
    keyword = "Bearer"
    
    def authenticate(self, request) -> Optional[Tuple[Employee, TokenData]]:
        """
        Authenticate the request using HEX IAM JWT.
        
        Returns:
            Tuple of (Employee, TokenData) if authentication successful
            None if no authentication credentials provided
            
        Raises:
            AuthenticationFailed if credentials are invalid
        """
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        
        if not auth_header:
            return None
        
        parts = auth_header.split()
        
        if parts[0].lower() != self.keyword.lower():
            return None
        
        if len(parts) != 2:
            raise exceptions.AuthenticationFailed("Invalid authorization header format")
        
        token = parts[1]
        
        try:
            # Decode and validate token
            token_data = hex_iam_client.decode_token(token)
            
            # Check expiration
            if hex_iam_client.is_token_expired(token):
                raise exceptions.AuthenticationFailed("Token has expired")
            
            # Get or create the Django user
            employee = self._get_or_sync_employee(token_data)
            
            # Store token data in request for later use
            request.hex_token = token
            request.hex_token_data = token_data
            
            return (employee, token_data)
            
        except HexIAMAuthenticationError as e:
            logger.warning(f"HEX IAM authentication failed: {e.message}")
            raise exceptions.AuthenticationFailed(e.message)
        except Exception as e:
            logger.error(f"Authentication error: {e}")
            raise exceptions.AuthenticationFailed("Invalid token")
    
    def authenticate_header(self, request) -> str:
        """Return the WWW-Authenticate header value."""
        return self.keyword
    
    def _get_or_sync_employee(self, token_data: TokenData) -> Employee:
        """
        Get existing employee or create a placeholder from HEX IAM data.
        
        In production, employees should be synced from HR system.
        This creates a minimal record if one doesn't exist.
        """
        role = token_data.role or "employee"
        
        employee, created = Employee.objects.get_or_create(
            hex_user_id=token_data.user_id,
            defaults={
                "hex_tenant_id": token_data.tenant_id,
                "email": token_data.email,
                "role": role,
                "username": token_data.email,
                "is_active": True
            }
        )
        
        if created:
            logger.info(f"Created employee record for {token_data.email}")
        elif employee.role != role:
            employee.role = role
            employee.save(update_fields=["role"])
        
        return employee


class HexIAMUser:
    """
    Lightweight user object for requests without Django user sync.
    
    Use this when you don't need full Django user features.
    """
    
    def __init__(self, token_data: TokenData):
        self.token_data = token_data
        self.id = token_data.user_id
        self.email = token_data.email
        self.tenant_id = token_data.tenant_id
        self.role = token_data.role
        self.policy = token_data.policy
        self.is_authenticated = True
        self.is_active = True
    
    def __str__(self):
        return self.email
    
    def has_permission(self, action: str, resource: str) -> bool:
        """Check if user has permission using embedded policy."""
        from .hex_iam_client import Action
        
        resource_permissions = self.policy.get(resource, 0)
        action_bit = Action[action.upper()].value
        return (resource_permissions & action_bit) == action_bit
    
    def get_permissions(self, resource: str) -> list[str]:
        """Get list of actions user can perform on resource."""
        from .hex_iam_client import Action
        
        permission_value = self.policy.get(resource, 0)
        return [
            action.name.lower()
            for action in Action
            if (permission_value & action.value) == action.value
        ]


class HexIAMLightweightAuthentication(authentication.BaseAuthentication):
    """
    Lightweight authentication that doesn't require Django user model.
    
    Use this for API-only endpoints that don't need full Django user features.
    Returns HexIAMUser instead of Employee model.
    """
    
    keyword = "Bearer"
    
    def authenticate(self, request) -> Optional[Tuple[HexIAMUser, TokenData]]:
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        
        if not auth_header:
            return None
        
        parts = auth_header.split()
        
        if parts[0].lower() != self.keyword.lower() or len(parts) != 2:
            return None
        
        token = parts[1]
        
        try:
            token_data = hex_iam_client.decode_token(token)
            
            if hex_iam_client.is_token_expired(token):
                raise exceptions.AuthenticationFailed("Token has expired")
            
            user = HexIAMUser(token_data)
            request.hex_token = token
            request.hex_token_data = token_data
            
            return (user, token_data)
            
        except Exception as e:
            logger.error(f"Lightweight auth error: {e}")
            raise exceptions.AuthenticationFailed("Invalid token")
    
    def authenticate_header(self, request) -> str:
        return self.keyword
