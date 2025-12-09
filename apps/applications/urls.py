"""Applications app URLs."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("apps", views.ApplicationViewSet, basename="applications")
router.register("entitlements", views.EntitlementViewSet, basename="entitlements")
router.register("packages", views.AccessPackageViewSet, basename="packages")
router.register("my-access", views.MyAccessViewSet, basename="my-access")

urlpatterns = [
    path("", include(router.urls)),
]
