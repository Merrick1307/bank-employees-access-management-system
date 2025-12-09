"""
HEX IAM Client - Integration with HEX IAM authentication and authorization system.

This client handles all communication with the HEX IAM API including:
- Authentication (login, logout, refresh)
- Session management
- Authorization checks (FGA/RBA)
- Policy management
"""
import logging
from dataclasses import dataclass
from enum import IntFlag
from typing import Any, Optional
from functools import lru_cache

import httpx
import jwt
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


class Action(IntFlag):
    """Bitwise permission actions matching HEX IAM."""
    READ = 1
    WRITE = 2
    DELETE = 4
    APPROVE = 8
    REJECT = 16
    EXECUTE = 32
    ASSIGN = 64
    MANAGE = 128
    EXPORT = 256
    IMPORT = 512
    ACTIVATE = 1024
    ARCHIVE = 2048


@dataclass
class TokenData:
    """Decoded JWT token data from HEX IAM."""
    email: str
    user_id: str
    tenant_id: str
    role: str
    policy: dict[str, int]
    exp: int
    iat: int
    jti: str


@dataclass
class Session:
    """Active session information."""
    jti: str
    device_info: dict | None
    ip_address: str | None
    created_at: str
    expires_at: str


class HexIAMError(Exception):
    """Base exception for HEX IAM errors."""
    def __init__(self, message: str, status_code: int = None, error_code: str = None):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(self.message)


class HexIAMAuthenticationError(HexIAMError):
    """Authentication failed."""
    pass


class HexIAMAuthorizationError(HexIAMError):
    """Authorization denied."""
    pass


class HexIAMConnectionError(HexIAMError):
    """Connection to HEX IAM failed."""
    pass


class HexIAMClient:
    """
    Client for HEX IAM API integration.
    
    Usage:
        client = HexIAMClient()
        
        # Authenticate
        tokens = await client.login(email, password, tenant_id)
        
        # Check permission
        can_approve = await client.authorize(token, "approve", "loan_applications")
        
        # Local permission check (no API call)
        can_read = client.check_permission_local(token, "read", "documents")
    """
    
    def __init__(self):
        self.config = settings.HEX_IAM
        self.base_url = f"{self.config['BASE_URL']}/api/{self.config['API_VERSION']}"
        self.timeout = self.config.get("TIMEOUT", 30)
        self.cache_ttl = self.config.get("CACHE_TTL", 300)
        self.live_authz = self.config.get("LIVE_AUTHZ", False)
        self.authz_cache_ttl = self.config.get("AUTHZ_CACHE_TTL", 60)
        
    def _get_client(self) -> httpx.AsyncClient:
        """Create async HTTP client."""
        return httpx.AsyncClient(
            timeout=self.timeout,
            headers={"Content-Type": "application/json"}
        )
    
    def _get_headers(self, token: str = None, tenant_id: str = None) -> dict:
        """Build request headers."""
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if tenant_id:
            headers["X-TENANT-ID"] = tenant_id
        return headers
    
    async def _handle_response(self, response: httpx.Response) -> dict:
        """Handle API response and raise appropriate exceptions."""
        if response.status_code == 401:
            raise HexIAMAuthenticationError(
                "Authentication failed or token expired",
                status_code=401,
                error_code="UNAUTHORIZED"
            )
        elif response.status_code == 403:
            raise HexIAMAuthorizationError(
                "Access denied",
                status_code=403,
                error_code="FORBIDDEN"
            )
        elif response.status_code >= 500:
            raise HexIAMConnectionError(
                "HEX IAM service unavailable",
                status_code=response.status_code,
                error_code="SERVICE_ERROR"
            )
        elif response.status_code >= 400:
            try:
                data = response.json()
                # Handle both {"error": {"message": "..."}} and {"detail": "..."} formats
                message = (
                    data.get("error", {}).get("message") or 
                    data.get("detail") or 
                    data.get("message") or 
                    "Request failed"
                )
                error_code = data.get("error", {}).get("code")
            except Exception:
                message = response.text or "Request failed"
                error_code = None
            raise HexIAMError(
                message,
                status_code=response.status_code,
                error_code=error_code
            )
        return response.json()

    async def login(
        self, 
        email: str, 
        password: str, 
        tenant_id: str,
        user_agent: str = None
    ) -> dict:
        """
        Authenticate user via HEX IAM.
        
        Returns:
            {"access_token": str, "token_type": str}
        """
        async with self._get_client() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/authenticate/token",
                    json={"email": email, "password": password},
                    headers={
                        "X-TENANT-ID": tenant_id,
                        "User-Agent": user_agent or "BEAMS/1.0"
                    }
                )
                data = await self._handle_response(response)
                logger.info(f"User {email} authenticated successfully")
                return data.get("data", {})
            except httpx.RequestError as e:
                logger.error(f"HEX IAM connection error: {e}")
                raise HexIAMConnectionError(f"Failed to connect to HEX IAM: {e}")
    
    async def logout(self, token: str, tenant_id: str = None) -> bool:
        """Logout and revoke token."""
        if not token:
            logger.warning("Logout called with empty token")
            return False
        
        # Extract tenant_id from token if not provided
        if not tenant_id:
            try:
                token_data = self.decode_token(token)
                tenant_id = token_data.tenant_id
            except Exception:
                pass
        
        async with self._get_client() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/authenticate/logout",
                    headers=self._get_headers(token, tenant_id)
                )
                await self._handle_response(response)
                logger.info("User logged out successfully from HEX IAM")
                return True
            except HexIAMError as e:
                logger.warning(f"HEX IAM logout failed: {e.message} (status={e.status_code})")
                return False
    
    async def logout_all(self, token: str, tenant_id: str = None) -> int:
        """Logout all sessions for user."""
        # Extract tenant_id from token if not provided
        if not tenant_id:
            try:
                token_data = self.decode_token(token)
                tenant_id = token_data.tenant_id
            except Exception:
                pass
        
        async with self._get_client() as client:
            response = await client.post(
                f"{self.base_url}/authenticate/logout-all",
                headers=self._get_headers(token, tenant_id)
            )
            data = await self._handle_response(response)
            count = data.get("data", {}).get("revoked_count", 0)
            logger.info(f"Revoked {count} sessions")
            return count
    
    async def logout_others(self, token: str, tenant_id: str = None) -> int:
        """Logout all other sessions except current."""
        # Extract tenant_id from token if not provided
        if not tenant_id:
            try:
                token_data = self.decode_token(token)
                tenant_id = token_data.tenant_id
            except Exception:
                pass
        
        async with self._get_client() as client:
            response = await client.post(
                f"{self.base_url}/authenticate/logout-others",
                headers=self._get_headers(token, tenant_id)
            )
            data = await self._handle_response(response)
            return data.get("data", {}).get("revoked_count", 0)
    
    async def refresh_token(self, token: str, refresh_token: str) -> dict:
        """Refresh access token."""
        async with self._get_client() as client:
            response = await client.get(
                f"{self.base_url}/authenticate/refresh",
                headers={
                    **self._get_headers(token),
                    "X-Refresh-Token": f"Refresh {refresh_token}"
                }
            )
            data = await self._handle_response(response)
            return data.get("data", {})
    
    async def get_sessions(self, token: str, tenant_id: str = None) -> list[Session]:
        """Get all active sessions for user."""
        # Extract tenant_id from token if not provided
        if not tenant_id:
            try:
                token_data = self.decode_token(token)
                tenant_id = token_data.tenant_id
            except Exception:
                pass
        
        async with self._get_client() as client:
            response = await client.get(
                f"{self.base_url}/authenticate/sessions",
                headers=self._get_headers(token, tenant_id)
            )
            data = await self._handle_response(response)
            return [
                Session(
                    jti=s["jti"],
                    device_info=s.get("device_info"),
                    ip_address=s.get("ip_address"),
                    created_at=s["created_at"],
                    expires_at=s["expires_at"]
                )
                for s in data.get("data", [])
            ]
    
    async def revoke_session(self, token: str, jti: str, tenant_id: str = None) -> bool:
        """Revoke a specific session."""
        # Extract tenant_id from token if not provided
        if not tenant_id:
            try:
                token_data = self.decode_token(token)
                tenant_id = token_data.tenant_id
            except Exception:
                pass
        
        async with self._get_client() as client:
            response = await client.delete(
                f"{self.base_url}/authenticate/sessions/{jti}",
                headers=self._get_headers(token, tenant_id)
            )
            return response.status_code == 204

    async def authorize(
        self,
        token: str,
        action: str,
        resource: str,
        grant_type: str = "fga",
        check_condition: bool = False,
        conditions: dict = None
    ) -> bool:
        """
        Check if user has permission via HEX IAM API.
        
        Use this for real-time authorization checks.
        For cached/local checks, use check_permission_local().
        """
        cache_key = f"hex_authz:{token[:20]}:{action}:{resource}"
        cached = cache.get(cache_key)
        if cached is not None:
            return cached
        
        async with self._get_client() as client:
            payload = {
                "action": action,
                "resource": resource,
                "grant_type": grant_type,
                "check_condition": check_condition,
            }
            if conditions:
                payload["conditions_to_check"] = conditions
            
            response = await client.post(
                f"{self.base_url}/authorize/authorize",
                json=payload,
                headers=self._get_headers(token)
            )
            
            if response.status_code == 200:
                result = response.json()
                cache.set(cache_key, result, self.cache_ttl)
                return result
            elif response.status_code == 401:
                raise HexIAMAuthenticationError("Token invalid or expired")
            return False
    
    def check_permission_local(
        self,
        token: str,
        action: str,
        resource: str
    ) -> bool:
        """
        Check permission locally using embedded policy in JWT.
        
        This is O(1) and doesn't require API call.
        Use for UI rendering and non-critical checks.
        """
        try:
            decoded = self.decode_token(token)
            policy = decoded.policy
            
            resource_permissions = policy.get(resource, 0)
            action_bit = Action[action.upper()].value
            
            return (resource_permissions & action_bit) == action_bit
        except Exception as e:
            logger.warning(f"Local permission check failed: {e}")
            return False
    
    def get_user_permissions(self, token: str, resource: str) -> list[str]:
        """Get list of actions user can perform on resource."""
        try:
            decoded = self.decode_token(token)
            permission_value = decoded.policy.get(resource, 0)
            
            return [
                action.name.lower()
                for action in Action
                if (permission_value & action.value) == action.value
            ]
        except Exception:
            return []

    def _get_authz_cache_key(self, user_id: str, action: str, resource: str) -> str:
        """Generate cache key for authorization decision."""
        return f"authz:{user_id}:{resource}:{action}"

    async def authorize_live(
        self,
        token: str,
        action: str,
        resource: str,
        resource_id: str = None,
        context: dict = None
    ) -> bool:
        """
        Check authorization by calling HEX IAM's authorize endpoint.
        
        This provides real-time authorization with:
        - Latest policy evaluation
        - Token revocation awareness
        - Attribute-based conditions
        
        Results are cached for AUTHZ_CACHE_TTL seconds.
        """
        try:
            decoded = self.decode_token(token)
            user_id = decoded.user_id
            tenant_id = decoded.tenant_id
            
            # Check cache first
            cache_key = self._get_authz_cache_key(user_id, action, resource)
            cached = cache.get(cache_key)
            if cached is not None:
                return cached
            
            # Call HEX IAM authorize endpoint
            async with self._get_client() as client:
                payload = {
                    "user_id": user_id,
                    "action": action,
                    "resource": resource,
                }
                if resource_id:
                    payload["resource_id"] = resource_id
                if context:
                    payload["context"] = context
                
                response = await client.post(
                    f"{self.base_url}/authorize/authorize",
                    json=payload,
                    headers=self._get_headers(token, tenant_id)
                )
                
                if response.status_code == 200:
                    data = response.json()
                    allowed = data.get("data", {}).get("allowed", False)
                    # Cache the decision
                    cache.set(cache_key, allowed, self.authz_cache_ttl)
                    return allowed
                elif response.status_code == 403:
                    cache.set(cache_key, False, self.authz_cache_ttl)
                    return False
                else:
                    # On error, fall back to local check
                    logger.warning(f"Live authz failed ({response.status_code}), falling back to local")
                    return self.check_permission_local(token, action, resource)
                    
        except Exception as e:
            logger.error(f"Live authorization error: {e}, falling back to local")
            return self.check_permission_local(token, action, resource)

    async def authorize(
        self,
        token: str,
        action: str,
        resource: str,
        resource_id: str = None,
        context: dict = None
    ) -> bool:
        """
        Unified authorization method.
        
        Behavior depends on LIVE_AUTHZ setting:
        - LIVE_AUTHZ=True: Calls HEX IAM's authorize endpoint (with caching)
        - LIVE_AUTHZ=False: Uses embedded policy in JWT token (instant)
        
        Args:
            token: JWT access token
            action: Action to authorize (read, write, delete, approve, etc.)
            resource: Resource being accessed
            resource_id: Optional specific resource ID
            context: Optional additional context for ABAC
            
        Returns:
            True if authorized, False otherwise
        """
        if self.live_authz:
            return await self.authorize_live(token, action, resource, resource_id, context)
        return self.check_permission_local(token, action, resource)

    def authorize_sync(self, token: str, action: str, resource: str) -> bool:
        """
        Synchronous authorization for Django views.
        
        Uses local check only (no API call) to avoid blocking.
        For live authorization in sync context, use async_to_sync(client.authorize).
        """
        return self.check_permission_local(token, action, resource)

    async def authorize_batch(
        self,
        token: str,
        checks: list[tuple[str, str]]  # [(action, resource), ...]
    ) -> dict[str, bool]:
        """
        Batch authorization check - efficient for checking multiple permissions.
        
        Args:
            token: JWT access token
            checks: List of (action, resource) tuples to check
            
        Returns:
            Dict mapping "resource:action" to authorization result
        """
        results = {}
        
        if not self.live_authz:
            # Local check - very fast, no batching needed
            for action, resource in checks:
                key = f"{resource}:{action}"
                results[key] = self.check_permission_local(token, action, resource)
            return results
        
        # Live authz - batch the API call
        try:
            decoded = self.decode_token(token)
            user_id = decoded.user_id
            tenant_id = decoded.tenant_id
            
            # Check cache for each, collect uncached
            uncached = []
            for action, resource in checks:
                key = f"{resource}:{action}"
                cache_key = self._get_authz_cache_key(user_id, action, resource)
                cached = cache.get(cache_key)
                if cached is not None:
                    results[key] = cached
                else:
                    uncached.append((action, resource))
            
            if not uncached:
                return results
            
            # Batch call to HEX IAM
            async with self._get_client() as client:
                response = await client.post(
                    f"{self.base_url}/authorize/batch",
                    json={
                        "user_id": user_id,
                        "checks": [{"action": a, "resource": r} for a, r in uncached]
                    },
                    headers=self._get_headers(token, tenant_id)
                )
                
                if response.status_code == 200:
                    data = response.json()
                    batch_results = data.get("data", {}).get("results", {})
                    
                    for action, resource in uncached:
                        key = f"{resource}:{action}"
                        allowed = batch_results.get(key, False)
                        results[key] = allowed
                        # Cache each result
                        cache_key = self._get_authz_cache_key(user_id, action, resource)
                        cache.set(cache_key, allowed, self.authz_cache_ttl)
                else:
                    # Fallback to local
                    for action, resource in uncached:
                        key = f"{resource}:{action}"
                        results[key] = self.check_permission_local(token, action, resource)
                        
        except Exception as e:
            logger.error(f"Batch authorization error: {e}")
            # Fallback to local for uncached
            for action, resource in checks:
                key = f"{resource}:{action}"
                if key not in results:
                    results[key] = self.check_permission_local(token, action, resource)
        
        return results

    async def get_user_policies(self, token: str) -> list[dict]:
        """Get current user's policies."""
        async with self._get_client() as client:
            response = await client.get(
                f"{self.base_url}/policies/me",
                headers=self._get_headers(token)
            )
            data = await self._handle_response(response)
            return data.get("data", [])
    
    async def get_policies_for_user(
        self, 
        token: str, 
        user_id: str,
        tenant_id: str
    ) -> list[dict]:
        """Get policies for a specific user (admin only)."""
        async with self._get_client() as client:
            response = await client.get(
                f"{self.base_url}/policies/user/{user_id}",
                headers={
                    **self._get_headers(token),
                    "X-TENANT-ID": tenant_id
                }
            )
            data = await self._handle_response(response)
            return data.get("data", [])
    
    async def create_policy(
        self,
        token: str,
        user_id: str,
        tenant_id: str,
        policy_id: str,
        resource: str,
        actions: list[str],
        conditions: dict = None
    ) -> dict:
        """Create a new policy for user."""
        async with self._get_client() as client:
            response = await client.post(
                f"{self.base_url}/policies/user/{user_id}",
                json={
                    "policy_id": policy_id,
                    "resource": resource,
                    "actions": actions,
                    "conditions": conditions or {}
                },
                headers={
                    **self._get_headers(token),
                    "X-TENANT-ID": tenant_id
                }
            )
            data = await self._handle_response(response)
            logger.info(f"Created policy {policy_id} for user {user_id}")
            return data.get("data", {})
    
    async def update_policy(
        self,
        token: str,
        user_id: str,
        tenant_id: str,
        policy_id: str,
        actions: list[str] = None,
        conditions: dict = None
    ) -> dict:
        """Update existing policy."""
        async with self._get_client() as client:
            payload = {}
            if actions is not None:
                payload["actions"] = actions
            if conditions is not None:
                payload["conditions"] = conditions
            
            response = await client.put(
                f"{self.base_url}/policies/user/{user_id}/{policy_id}",
                json=payload,
                headers={
                    **self._get_headers(token),
                    "X-TENANT-ID": tenant_id
                }
            )
            data = await self._handle_response(response)
            return data.get("data", {})
    
    async def delete_policy(
        self,
        token: str,
        user_id: str,
        tenant_id: str,
        policy_id: str
    ) -> bool:
        """Delete a policy."""
        async with self._get_client() as client:
            response = await client.delete(
                f"{self.base_url}/policies/user/{user_id}/{policy_id}",
                headers={
                    **self._get_headers(token),
                    "X-TENANT-ID": tenant_id
                }
            )
            if response.status_code == 204:
                logger.info(f"Deleted policy {policy_id} for user {user_id}")
                return True
            return False
    
    async def bulk_assign_policy(
        self,
        token: str,
        tenant_id: str,
        user_ids: list[str],
        policy_id: str,
        resource: str,
        actions: list[str],
        conditions: dict = None
    ) -> dict:
        """Assign policy to multiple users."""
        async with self._get_client() as client:
            response = await client.post(
                f"{self.base_url}/policies/bulk-assign",
                json={
                    "user_ids": user_ids,
                    "policy_id": policy_id,
                    "resource": resource,
                    "actions": actions,
                    "conditions": conditions or {}
                },
                headers={
                    **self._get_headers(token),
                    "X-TENANT-ID": tenant_id
                }
            )
            data = await self._handle_response(response)
            return data.get("data", {})

    def decode_token(self, token: str, verify: bool = False) -> TokenData:
        """
        Decode JWT token and return structured data.
        
        Args:
            token: JWT access token
            verify: If True, verify signature (requires secret key)
        """
        options = {"verify_signature": verify, "verify_exp": False}
        payload = jwt.decode(token, options=options, algorithms=["HS256"])
        header = jwt.get_unverified_header(token)
        
        return TokenData(
            email=payload.get("sub", ""),
            user_id=payload.get("user_id", ""),
            tenant_id=payload.get("tenant_id", ""),
            role=payload.get("role", ""),
            policy=payload.get("policy", {}),
            exp=payload.get("exp", 0),
            iat=payload.get("iat", 0),
            jti=header.get("jti", "")
        )
    
    def is_token_expired(self, token: str) -> bool:
        """Check if token is expired."""
        import time
        try:
            decoded = self.decode_token(token)
            return decoded.exp < time.time()
        except Exception:
            return True
    
    def get_token_expiry_seconds(self, token: str) -> int:
        """Get seconds until token expires."""
        import time
        try:
            decoded = self.decode_token(token)
            return max(0, decoded.exp - int(time.time()))
        except Exception:
            return 0

    def get_oauth_config(self) -> dict:
        """Get OAuth configuration from settings."""
        return {
            "client_id": self.config.get("CLIENT_ID"),
            "client_secret": self.config.get("CLIENT_SECRET"),
            "authorize_url": f"{self.config['BASE_URL']}/api/{self.config['API_VERSION']}/oidc/authorize",
            "token_url": f"{self.config['BASE_URL']}/api/{self.config['API_VERSION']}/oidc/token",
            "userinfo_url": f"{self.config['BASE_URL']}/api/{self.config['API_VERSION']}/oidc/userinfo",
            "logout_url": f"{self.config['BASE_URL']}/api/{self.config['API_VERSION']}/oidc/logout",
        }
    
    def build_authorization_url(
        self, 
        redirect_uri: str, 
        state: str,
        scope: str = "openid profile email",
        nonce: str = None
    ) -> str:
        """
        Build the OAuth2 authorization URL.
        
        Args:
            redirect_uri: Where to redirect after authorization
            state: CSRF protection state value
            scope: OAuth scopes requested
            nonce: Optional nonce for OIDC
            
        Returns:
            Full authorization URL to redirect user to
        """
        import urllib.parse
        
        config = self.get_oauth_config()
        params = {
            "client_id": config["client_id"],
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": scope,
            "state": state,
        }
        if nonce:
            params["nonce"] = nonce
            
        query_string = urllib.parse.urlencode(params)
        return f"{config['authorize_url']}?{query_string}"
    
    async def exchange_code_for_tokens(
        self, 
        code: str, 
        redirect_uri: str
    ) -> dict:
        """
        Exchange authorization code for tokens.
        
        Args:
            code: Authorization code from callback
            redirect_uri: Must match the one used in authorization request
            
        Returns:
            Token response with access_token, refresh_token, id_token, etc.
        """
        config = self.get_oauth_config()
        
        async with self._get_client() as client:
            try:
                response = await client.post(
                    config["token_url"],
                    data={
                        "grant_type": "authorization_code",
                        "code": code,
                        "redirect_uri": redirect_uri,
                        "client_id": config["client_id"],
                        "client_secret": config["client_secret"],
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"}
                )
                
                if response.status_code != 200:
                    error_data = response.json()
                    error_msg = error_data.get("error_description", error_data.get("error", "Token exchange failed"))
                    raise HexIAMAuthenticationError(error_msg, status_code=response.status_code)
                
                data = response.json()
                logger.info("Successfully exchanged authorization code for tokens")
                return data
                
            except httpx.RequestError as e:
                logger.error(f"HEX IAM connection error during token exchange: {e}")
                raise HexIAMConnectionError(f"Failed to connect to HEX IAM: {e}")
    
    async def get_userinfo_from_token(self, access_token: str) -> dict:
        """
        Get user information from the userinfo endpoint.
        
        Args:
            access_token: Valid access token
            
        Returns:
            User info dict with sub, email, name, etc.
        """
        config = self.get_oauth_config()
        
        async with self._get_client() as client:
            try:
                response = await client.get(
                    config["userinfo_url"],
                    headers={"Authorization": f"Bearer {access_token}"}
                )
                return await self._handle_response(response)
            except httpx.RequestError as e:
                logger.error(f"HEX IAM userinfo error: {e}")
                raise HexIAMConnectionError(f"Failed to get user info: {e}")
    
    def build_logout_url(
        self, 
        id_token_hint: str = None,
        post_logout_redirect_uri: str = None,
        state: str = None
    ) -> str:
        """
        Build the OIDC logout URL.
        
        Args:
            id_token_hint: The ID token for logout
            post_logout_redirect_uri: Where to redirect after logout
            state: Optional state parameter
            
        Returns:
            Full logout URL
        """
        import urllib.parse
        
        config = self.get_oauth_config()
        params = {}
        
        if id_token_hint:
            params["id_token_hint"] = id_token_hint
        if post_logout_redirect_uri:
            params["post_logout_redirect_uri"] = post_logout_redirect_uri
        if state:
            params["state"] = state
            
        if params:
            query_string = urllib.parse.urlencode(params)
            return f"{config['logout_url']}?{query_string}"
        return config["logout_url"]


# Singleton instance
hex_iam_client = HexIAMClient()
