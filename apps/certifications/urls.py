"""Certifications app URLs."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("campaigns", views.CertificationCampaignViewSet, basename="campaigns")
router.register("items", views.CertificationItemViewSet, basename="items")

urlpatterns = [
    path("", include(router.urls)),
]
