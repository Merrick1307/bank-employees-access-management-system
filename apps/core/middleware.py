"""
BEAMS Middleware.

Handles HEX IAM token validation and request context.
"""
import logging
import time
import uuid

from django.http import JsonResponse

from .hex_iam_client import hex_iam_client

logger = logging.getLogger(__name__)


class HexIAMAuthenticationMiddleware:
    """
    Middleware for HEX IAM JWT validation.
    
    Validates tokens and adds user context to requests.
    For public endpoints, allows requests without authentication.
    """
    
    PUBLIC_PATHS = [
        "/api/v1/auth/login/",
        "/api/v1/auth/refresh/",
        "/api/schema/",
        "/api/docs/",
        "/admin/",
        "/health/",
    ]
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Add request ID for tracing
        request.request_id = request.META.get(
            "HTTP_X_REQUEST_ID",
            str(uuid.uuid4())
        )
        
        # Skip auth for public paths
        if self._is_public_path(request.path):
            return self.get_response(request)
        
        # Check for Authorization header
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        
        if not auth_header:
            # Let DRF handle authentication
            return self.get_response(request)
        
        # Validate token format
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return self.get_response(request)
        
        token = parts[1]
        
        # Check token expiration
        if hex_iam_client.is_token_expired(token):
            return JsonResponse(
                {"error": "Token expired", "code": "TOKEN_EXPIRED"},
                status=401
            )
        
        # Decode token and attach to request
        try:
            token_data = hex_iam_client.decode_token(token)
            request.hex_token = token
            request.hex_token_data = token_data
        except Exception as e:
            logger.warning(f"Token decode failed: {e}")
            return JsonResponse(
                {"error": "Invalid token", "code": "INVALID_TOKEN"},
                status=401
            )
        
        return self.get_response(request)
    
    def _is_public_path(self, path: str) -> bool:
        """Check if path is public (no auth required)."""
        for public_path in self.PUBLIC_PATHS:
            if path.startswith(public_path):
                return True
        return False


class RequestLoggingMiddleware:
    """
    Middleware for request/response logging.
    
    Logs request details for debugging and audit purposes.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        start_time = time.time()
        
        response = self.get_response(request)
        
        duration = time.time() - start_time
        
        # Log request (skip health checks and static files)
        if not request.path.startswith(("/health", "/static")):
            logger.info(
                f"{request.method} {request.path} "
                f"status={response.status_code} "
                f"duration={duration:.3f}s "
                f"user={getattr(request, 'hex_token_data', {}).email if hasattr(request, 'hex_token_data') and request.hex_token_data else 'anonymous'}"
            )
        
        # Add request ID to response headers
        if hasattr(request, "request_id"):
            response["X-Request-ID"] = request.request_id
        
        return response


class TenantContextMiddleware:
    """
    Middleware for tenant context.
    
    Ensures tenant isolation for multi-tenant operations.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Get tenant from header or token
        tenant_id = request.META.get("HTTP_X_TENANT_ID")
        
        if not tenant_id and hasattr(request, "hex_token_data"):
            tenant_id = request.hex_token_data.tenant_id
        
        request.tenant_id = tenant_id
        
        return self.get_response(request)
