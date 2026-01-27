"""Core app URLs - Authentication via HEX IAM."""
from django.urls import path
from . import views

urlpatterns = [
    # Session management
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("logout-all/", views.LogoutAllView.as_view(), name="logout-all"),
    path("refresh/", views.RefreshTokenView.as_view(), name="refresh"),
    path("sessions/", views.SessionsView.as_view(), name="sessions"),
    path("sessions/<str:jti>/", views.RevokeSessionView.as_view(), name="revoke-session"),
    path("me/", views.CurrentUserView.as_view(), name="current-user"),
    
    # Authorization test (for JWT Debugger demo)
    path("authorize-test/", views.AuthorizeTestView.as_view(), name="authorize-test"),
    
    # OAuth/OIDC flow (preferred method - no tenant_id needed)
    path("oauth/authorize/", views.OAuthInitiateView.as_view(), name="oauth-authorize"),
    path("oauth/callback/", views.OAuthCallbackView.as_view(), name="oauth-callback"),
    path("oauth/logout/", views.OAuthLogoutView.as_view(), name="oauth-logout"),
]
