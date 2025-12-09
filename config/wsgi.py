"""WSGI config for BEAMS project."""
import os
import sys
from pathlib import Path

# Ensure beams directory is in Python path
beams_dir = Path(__file__).resolve().parent.parent
if str(beams_dir) not in sys.path:
    sys.path.insert(0, str(beams_dir))

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_wsgi_application()
