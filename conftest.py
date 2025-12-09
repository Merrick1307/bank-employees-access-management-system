"""
Pytest configuration and path setup.

This file ensures the apps package is importable.
"""
import os
import sys
from pathlib import Path

import django
from django.conf import settings

# Add beams directory to Python path
BEAMS_DIR = Path(__file__).resolve().parent
if str(BEAMS_DIR) not in sys.path:
    sys.path.insert(0, str(BEAMS_DIR))

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()


# Pytest fixtures
import pytest


@pytest.fixture(scope="session")
def django_db_setup():
    """Setup test database."""
    pass


@pytest.fixture
def api_client():
    """DRF API test client."""
    from rest_framework.test import APIClient
    return APIClient()
