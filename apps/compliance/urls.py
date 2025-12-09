"""Compliance app URLs."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("sod-rules", views.SoDRuleViewSet, basename="sod-rules")
router.register("violations", views.SoDViolationViewSet, basename="violations")
router.register("reports", views.ComplianceReportViewSet, basename="reports")
router.register("dashboard", views.ComplianceDashboardViewSet, basename="dashboard")

urlpatterns = [
    path("", include(router.urls)),
]
