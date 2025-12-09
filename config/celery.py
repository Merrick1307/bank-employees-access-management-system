"""Celery configuration for BEAMS."""
import os
import sys
from pathlib import Path

# Ensure beams directory is in Python path
beams_dir = Path(__file__).resolve().parent.parent
if str(beams_dir) not in sys.path:
    sys.path.insert(0, str(beams_dir))

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("beams")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f"Request: {self.request!r}")
