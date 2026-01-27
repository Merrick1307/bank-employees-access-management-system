"""
Django settings for BEAMS project - Base configuration.
"""
import os
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "change-me-in-production")

DEBUG = True

ALLOWED_HOSTS = []

# Application definition
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "corsheaders",
    "django_filters",
    "django_celery_beat",
    "drf_spectacular",
    "simple_history",
]

LOCAL_APPS = [
    "apps.core",
    "apps.employees",
    "apps.access_requests",
    "apps.certifications",
    "apps.compliance",
    "apps.applications",
    "apps.audit",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "simple_history.middleware.HistoryRequestMiddleware",
    "apps.core.middleware.HexIAMAuthenticationMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Database
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("BEAMS_DB_NAME", "beams"),
        "USER": os.getenv("BEAMS_DB_USER", "postgres"),
        "PASSWORD": os.getenv("BEAMS_DB_PASSWORD", "postgres"),
        "HOST": os.getenv("BEAMS_DB_HOST", "localhost"),
        "PORT": os.getenv("BEAMS_DB_PORT", "5432"),
    }
}

# Cache - Use Redis if REDIS_URL is set, otherwise use local memory cache
REDIS_URL = os.getenv("REDIS_URL")
if REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        }
    }
else:
    # Fallback to local memory cache for development without Redis
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "unique-snowflake",
        }
    }

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Custom user model
AUTH_USER_MODEL = "employees.Employee"

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Django REST Framework
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.core.authentication.HexIAMAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "EXCEPTION_HANDLER": "apps.core.exceptions.custom_exception_handler",
}

# DRF Spectacular (OpenAPI)
SPECTACULAR_SETTINGS = {
    "TITLE": "BEAMS API",
    "DESCRIPTION": "Bank Employee Access Management System API",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# Celery Configuration
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"

# HEX IAM Configuration
HEX_IAM = {
    "BASE_URL": os.getenv("HEX_IAM_URL", "http://localhost:8000"),
    "API_VERSION": "v1",
    "TENANT_ID": os.getenv("HEX_IAM_TENANT_ID"),
    "TIMEOUT": 30,
    "RETRY_ATTEMPTS": 3,
    "CACHE_TTL": 300,  # 5 minutes for authz cache
    # OAuth/OIDC Configuration
    "CLIENT_ID": os.getenv("HEX_IAM_CLIENT_ID"),
    "CLIENT_SECRET": os.getenv("HEX_IAM_CLIENT_SECRET"),
    # Authorization Mode: True = call HEX IAM for each authz check, False = use embedded policy
    "LIVE_AUTHZ": os.getenv("HEX_IAM_LIVE_AUTHZ", "false").lower() == "true",
    # Authz cache settings (when LIVE_AUTHZ=True)
    "AUTHZ_CACHE_TTL": int(os.getenv("HEX_IAM_AUTHZ_CACHE_TTL", "60")),  # seconds
    "AUTHZ_BATCH_SIZE": int(os.getenv("HEX_IAM_AUTHZ_BATCH_SIZE", "10")),  # batch multiple checks
}

# Frontend URL for OAuth redirects
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

# Access Request Settings
ACCESS_REQUEST = {
    "AUTO_EXPIRE_DAYS": 30,
    "ESCALATION_HOURS": 48,
    "EMERGENCY_ACCESS_DURATION_HOURS": 24,
    "MAX_PENDING_REQUESTS_PER_USER": 10,
}

# Certification Settings
CERTIFICATION = {
    "DEFAULT_CAMPAIGN_DURATION_DAYS": 30,
    "REMINDER_DAYS_BEFORE_DUE": [7, 3, 1],
    "AUTO_REVOKE_UNCERTIFIED": True,
}

# Audit Settings
AUDIT = {
    "RETENTION_DAYS": 2555,  # ~7 years for compliance
    "BATCH_SIZE": 100,
}

# Logging
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {process:d} {thread:d} {message}",
            "style": "{",
        },
        "simple": {
            "format": "{levelname} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": os.getenv("DJANGO_LOG_LEVEL", "INFO"),
            "propagate": False,
        },
        "apps": {
            "handlers": ["console"],
            "level": "DEBUG",
            "propagate": False,
        },
    },
}
