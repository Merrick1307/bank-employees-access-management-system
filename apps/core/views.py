"""
Core views - Authentication via HEX IAM.
"""
import logging
import secrets
from asgiref.sync import async_to_sync

from django.conf import settings
from django.http import HttpResponseRedirect
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .hex_iam_client import hex_iam_client, HexIAMError, HexIAMAuthenticationError, HexIAMConnectionError
from .serializers import TokenResponseSerializer
from apps.audit.models import AuditLog


logger = logging.getLogger(__name__)


class LogoutView(APIView):
    """
    Logout current session.
    
    POST /api/v1/auth/logout/
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        token = getattr(request, "hex_token", None)
        
        if not token:
            logger.warning("Logout called without token")
            # Still return success - user wants to logout
            return Response({"message": "Logged out successfully"})
        
        try:
            result = async_to_sync(hex_iam_client.logout)(token)
            if not result:
                logger.warning("HEX IAM logout returned False")
        except HexIAMError as e:
            logger.warning(f"HEX IAM logout error (continuing anyway): {e}")
        
        # Always log logout and return success - user intent is to logout
        AuditLog.log(
            AuditLog.EventType.LOGOUT,
            "User logged out",
            actor=request.user,
            request=request
        )
        
        return Response({"message": "Logged out successfully"})


class LogoutAllView(APIView):
    """
    Logout all sessions for current user.
    
    POST /api/v1/auth/logout-all/
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        token = getattr(request, "hex_token", None)
        
        if not token:
            return Response({
                "message": "No active sessions",
                "revoked_count": 0
            })
        
        try:
            count = async_to_sync(hex_iam_client.logout_all)(token)
            
            AuditLog.log(
                AuditLog.EventType.LOGOUT,
                f"User logged out from {count} sessions",
                actor=request.user,
                request=request,
                metadata={"revoked_count": count}
            )
            
            return Response({
                "message": f"Logged out from {count} sessions",
                "revoked_count": count
            })
            
        except HexIAMError as e:
            logger.warning(f"Logout all error: {e}")
            # Return success anyway - user wanted to logout
            return Response({
                "message": "Logged out",
                "revoked_count": 0
            })


class RefreshTokenView(APIView):
    """
    Refresh access token.
    
    POST /api/v1/auth/refresh/
    """
    permission_classes = [AllowAny]
    
    def post(self, request):
        access_token = request.data.get("access_token")
        refresh_token = request.data.get("refresh_token")
        
        if not access_token or not refresh_token:
            return Response(
                {"error": "access_token and refresh_token required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            tokens = async_to_sync(hex_iam_client.refresh_token)(
                access_token, refresh_token
            )
            return Response(TokenResponseSerializer(tokens).data)
            
        except HexIAMAuthenticationError:
            return Response(
                {"error": "Token refresh failed"},
                status=status.HTTP_401_UNAUTHORIZED
            )


class SessionsView(APIView):
    """
    List active sessions.
    
    GET /api/v1/auth/sessions/
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        token = getattr(request, "hex_token", None)
        
        if not token:
            return Response({"sessions": []})
        
        try:
            sessions = async_to_sync(hex_iam_client.get_sessions)(token)
            return Response({
                "sessions": [
                    {
                        "jti": s.jti,
                        "device_info": s.device_info,
                        "ip_address": s.ip_address,
                        "created_at": s.created_at,
                        "expires_at": s.expires_at,
                    }
                    for s in sessions
                ]
            })
        except HexIAMError as e:
            logger.warning(f"Failed to fetch sessions: {e}")
            # Return empty sessions rather than error for better UX
            return Response({"sessions": []})


class RevokeSessionView(APIView):
    """
    Revoke a specific session.
    
    DELETE /api/v1/auth/sessions/{jti}/
    """
    permission_classes = [IsAuthenticated]
    
    def delete(self, request, jti):
        token = getattr(request, "hex_token", None)
        
        try:
            revoked = async_to_sync(hex_iam_client.revoke_session)(token, jti)
            
            if revoked:
                AuditLog.log(
                    AuditLog.EventType.LOGOUT,
                    f"Session {jti} revoked",
                    actor=request.user,
                    request=request
                )
                return Response(status=status.HTTP_204_NO_CONTENT)
            else:
                return Response(
                    {"error": "Session not found"},
                    status=status.HTTP_404_NOT_FOUND
                )
        except HexIAMError:
            return Response(
                {"error": "Failed to revoke session"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CurrentUserView(APIView):
    """
    Get current user info from token.
    
    GET /api/v1/auth/me/
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        token_data = getattr(request, "hex_token_data", None)
        
        if not token_data:
            return Response(
                {"error": "No user data"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        return Response({
            "user_id": token_data.user_id,
            "email": token_data.email,
            "tenant_id": token_data.tenant_id,
            "role": token_data.role,
            "permissions": token_data.policy,
        })


class OAuthInitiateView(APIView):
    """
    Initiate OAuth2 flow - redirects to HEX IAM authorization.
    
    GET /api/v1/auth/oauth/authorize/
    """
    permission_classes = [AllowAny]
    
    def get(self, request):
        # Generate state for CSRF protection
        state = secrets.token_urlsafe(32)
        nonce = secrets.token_urlsafe(16)
        
        from django.core.cache import cache
        from django.conf import settings
        cache.set(f"oauth_state:{state}", {"nonce": nonce}, timeout=600)
        
        callback_url = "http://localhost:8001/api/v1/auth/oauth/callback/" if settings.DEBUG else request.build_absolute_uri("/api/v1/auth/oauth/callback/")
        
        # Get authorization URL from HEX IAM client
        auth_url = hex_iam_client.build_authorization_url(
            redirect_uri=callback_url,
            state=state,
            scope="openid profile email",
            nonce=nonce
        )
        
        return Response({
            "authorization_url": auth_url,
            "state": state
        })


class OAuthCallbackView(APIView):
    """
    OAuth2 callback - exchanges authorization code for tokens.
    
    GET /api/v1/auth/oauth/callback/?code=xxx&state=xxx
    """
    permission_classes = [AllowAny]
    
    def get(self, request):
        code = request.query_params.get("code")
        state = request.query_params.get("state")
        error = request.query_params.get("error")
        error_description = request.query_params.get("error_description")
        
        # Handle OAuth errors
        if error:
            logger.warning(f"OAuth error: {error} - {error_description}")
            # Redirect to frontend with error
            frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')
            return HttpResponseRedirect(
                f"{frontend_url}/login?error={error}&error_description={error_description or error}"
            )
        
        if not code or not state:
            return Response(
                {"error": "Missing code or state parameter"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Verify state
        from django.core.cache import cache
        state_data = cache.get(f"oauth_state:{state}")
        if not state_data:
            logger.warning(f"Invalid OAuth state: {state}")
            return Response(
                {"error": "Invalid or expired state"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Remove state after use
        cache.delete(f"oauth_state:{state}")
        
        # Build callback URL (must match the one used in authorization)
        callback_url = request.build_absolute_uri("/api/v1/auth/oauth/callback/")
        
        try:
            # Exchange code for tokens
            tokens = async_to_sync(hex_iam_client.exchange_code_for_tokens)(
                code=code,
                redirect_uri=callback_url
            )
            
            # Extract user info from access token
            access_token = tokens.get("access_token")
            if access_token:
                try:
                    token_data = hex_iam_client.decode_token(access_token)
                    
                    AuditLog.log(
                        AuditLog.EventType.LOGIN,
                        f"User {token_data.email} logged in via OAuth",
                        tenant_id=token_data.tenant_id,
                        request=request,
                        actor_email=token_data.email
                    )
                except Exception as e:
                    logger.warning(f"Failed to decode token: {e}")
            
            # For API response (JSON)
            accept_header = request.headers.get("Accept", "")
            if "application/json" in accept_header:
                return Response({
                    "access_token": tokens.get("access_token"),
                    "refresh_token": tokens.get("refresh_token"),
                    "id_token": tokens.get("id_token"),
                    "token_type": tokens.get("token_type", "Bearer"),
                    "expires_in": tokens.get("expires_in", 3600),
                })
            
            # For browser redirect - redirect to frontend with tokens
            frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')
            # Pass tokens via URL fragment (safer than query string)
            import urllib.parse
            token_params = urllib.parse.urlencode({
                "access_token": tokens.get("access_token", ""),
                "refresh_token": tokens.get("refresh_token", ""),
                "id_token": tokens.get("id_token", ""),
            })
            return HttpResponseRedirect(f"{frontend_url}/auth/callback#{token_params}")
            
        except HexIAMAuthenticationError as e:
            logger.error(f"OAuth token exchange failed: {e.message}")
            return Response(
                {"error": "Authentication failed", "detail": e.message},
                status=status.HTTP_401_UNAUTHORIZED
            )
        except HexIAMConnectionError as e:
            logger.error(f"OAuth connection error: {e.message}")
            return Response(
                {"error": "Service unavailable", "detail": str(e)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        except Exception as e:
            logger.exception(f"OAuth callback error: {e}")
            return Response(
                {"error": "Internal error", "detail": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class OAuthLogoutView(APIView):
    """
    OIDC logout - redirects to HEX IAM logout endpoint.
    
    POST /api/v1/auth/oauth/logout/
    """
    permission_classes = [AllowAny]
    
    def post(self, request):
        id_token = request.data.get("id_token")
        
        # Build post-logout redirect URL
        frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')
        post_logout_uri = f"{frontend_url}/login"
        
        # Build OIDC logout URL
        logout_url = hex_iam_client.build_logout_url(
            id_token_hint=id_token,
            post_logout_redirect_uri=post_logout_uri,
            state=secrets.token_urlsafe(16)
        )
        
        AuditLog.log(
            AuditLog.EventType.LOGOUT,
            "User logged out via OAuth",
            request=request
        )
        
        return Response({"logout_url": logout_url})


class AuthorizeTestView(APIView):
    """
    Test authorization check - for JWT Debugger demo.
    
    POST /api/v1/auth/authorize-test/
    
    Demonstrates both local (O(1)) and live (API call) authorization modes.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        resource = request.data.get("resource")
        action = request.data.get("action")
        mode = request.data.get("mode", "local")  # "local" or "live"
        
        if not resource or not action:
            return Response(
                {"error": "resource and action are required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        token = getattr(request, "hex_token", None)
        if not token:
            return Response(
                {"error": "No token available"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        try:
            if mode == "live":
                # Call HEX IAM's /authorize/authorize endpoint
                allowed = async_to_sync(hex_iam_client.authorize_live)(
                    token=token,
                    action=action,
                    resource=resource
                )
                method = "live"
            else:
                # O(1) local check using embedded JWT policy
                allowed = hex_iam_client.check_permission_local(
                    token=token,
                    action=action,
                    resource=resource
                )
                method = "local"
            
            return Response({
                "allowed": allowed,
                "resource": resource,
                "action": action,
                "method": method,
                "live_authz_enabled": hex_iam_client.live_authz,
            })
            
        except HexIAMError as e:
            logger.error(f"Authorization test error: {e}")
            return Response(
                {"error": str(e.message), "allowed": False},
                status=status.HTTP_200_OK
            )
