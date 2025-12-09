"""Employees app URLs."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("departments", views.DepartmentViewSet, basename="departments")
router.register("groups", views.EmployeeGroupViewSet, basename="groups")
router.register("", views.EmployeeViewSet, basename="employees")

urlpatterns = [
    path("", include(router.urls)),
]
