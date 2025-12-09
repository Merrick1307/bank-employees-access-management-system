"""
Custom exception handling for BEAMS.
"""
import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

from .hex_iam_client import HexIAMError, HexIAMAuthenticationError, HexIAMAuthorizationError

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Custom exception handler for DRF.
    
    Handles HEX IAM errors and provides consistent error responses.
    """
    # Handle HEX IAM errors
    if isinstance(exc, HexIAMAuthenticationError):
        return Response(
            {
                "error": "Authentication failed",
                "code": exc.error_code or "AUTHENTICATION_FAILED",
                "message": exc.message,
            },
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    if isinstance(exc, HexIAMAuthorizationError):
        return Response(
            {
                "error": "Access denied",
                "code": exc.error_code or "FORBIDDEN",
                "message": exc.message,
            },
            status=status.HTTP_403_FORBIDDEN
        )
    
    if isinstance(exc, HexIAMError):
        logger.error(f"HEX IAM error: {exc.message}", exc_info=True)
        return Response(
            {
                "error": "IAM service error",
                "code": exc.error_code or "IAM_ERROR",
                "message": exc.message,
            },
            status=exc.status_code or status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    
    # Call DRF's default exception handler
    response = exception_handler(exc, context)
    
    if response is not None:
        # Standardize error format
        if isinstance(response.data, dict):
            if "detail" in response.data:
                response.data = {
                    "error": response.data["detail"],
                    "code": getattr(exc, "default_code", "ERROR"),
                }
        elif isinstance(response.data, list):
            response.data = {
                "error": "Validation failed",
                "code": "VALIDATION_ERROR",
                "details": response.data,
            }
    
    return response


class BEAMSException(Exception):
    """Base exception for BEAMS."""
    
    def __init__(self, message: str, code: str = None, status_code: int = 400):
        self.message = message
        self.code = code or "BEAMS_ERROR"
        self.status_code = status_code
        super().__init__(self.message)


class AccessRequestError(BEAMSException):
    """Access request related errors."""
    pass


class ApprovalError(BEAMSException):
    """Approval workflow errors."""
    pass


class ProvisioningError(BEAMSException):
    """Provisioning to HEX IAM errors."""
    pass


class SoDViolationError(BEAMSException):
    """Segregation of Duties violation."""
    
    def __init__(self, message: str, violations: list = None):
        self.violations = violations or []
        super().__init__(message, code="SOD_VIOLATION", status_code=409)


class CertificationError(BEAMSException):
    """Access certification errors."""
    pass
