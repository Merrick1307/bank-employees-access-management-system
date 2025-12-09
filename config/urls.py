"""BEAMS URL Configuration."""
from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    # Admin
    path("admin/", admin.site.urls),
    
    # API Documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    
    # API v1
    path("api/v1/", include([
        path("auth/", include("apps.core.urls")),
        path("employees/", include("apps.employees.urls")),
        path("access-requests/", include("apps.access_requests.urls")),
        path("certifications/", include("apps.certifications.urls")),
        path("compliance/", include("apps.compliance.urls")),
        path("applications/", include("apps.applications.urls")),
        path("audit/", include("apps.audit.urls")),
    ])),
]
