# ruff: noqa: F403, F405
"""تنظیمات production. همه‌ی رازها فقط از متغیرهای محیطی خوانده می‌شوند."""

import os

from django.core.exceptions import ImproperlyConfigured

from .base import *


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ImproperlyConfigured(f"متغیر محیطی {name} تنظیم نشده است.")
    return value


def _csv(name: str) -> list[str]:
    return [item.strip() for item in os.environ.get(name, "").split(",") if item.strip()]


def _bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


DEBUG = False

SECRET_KEY = _required("DJANGO_SECRET_KEY")
if len(SECRET_KEY) < 50 or SECRET_KEY.startswith("django-insecure"):
    raise ImproperlyConfigured("DJANGO_SECRET_KEY باید تصادفی و حداقل ۵۰ نویسه باشد.")

_hosts = _csv("DJANGO_ALLOWED_HOSTS")
if not _hosts:
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS تنظیم نشده است.")
# localhost فقط برای healthcheck داخلی کانتینر است؛ از بیرون فقط Nginx دیده می‌شود.
ALLOWED_HOSTS = [*_hosts, "localhost", "127.0.0.1"]
CSRF_TRUSTED_ORIGINS = [f"https://{host}" for host in _hosts]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": _required("POSTGRES_DB"),
        "USER": _required("POSTGRES_USER"),
        "PASSWORD": _required("POSTGRES_PASSWORD"),
        "HOST": os.environ.get("DATABASE_HOST", "db"),
        "PORT": os.environ.get("DATABASE_PORT", "5432"),
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
    }
}

STATIC_ROOT = os.environ.get("STATIC_ROOT", "/app/staticfiles")

# پشت Nginx: TLS در Nginx تمام می‌شود و تغییر مسیر HTTP→HTTPS هم آنجا انجام می‌شود.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = False
SILENCED_SYSTEM_CHECKS = ["security.W008"]
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
# ابتدا کم است تا اشتباه در HTTPS قفل نکند؛ بعد از اطمینان به ۳۱۵۳۶۰۰۰ برسانید.
SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "3600"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = False

# ایمیل (اجباری: توکن‌های تأیید و بازیابی نباید در لاگ بیایند)
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = _required("EMAIL_HOST")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = _bool("EMAIL_USE_TLS", True)
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = _required("DEFAULT_FROM_EMAIL")
FRONTEND_URL = _required("FRONTEND_URL")

REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "NUM_PROXIES": 1,  # فقط Nginx جلوی برنامه است؛ برای throttling بر اساس IP واقعی
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"std": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "std"}},
    "root": {"handlers": ["console"], "level": os.environ.get("DJANGO_LOG_LEVEL", "INFO")},
}


JWT_SIGNING_KEY = _required("JWT_SIGNING_KEY")

if len(JWT_SIGNING_KEY.encode("utf-8")) < 50:
    raise ImproperlyConfigured(
        "JWT_SIGNING_KEY باید حداقل ۵۰ بایت باشد."
    )

SIMPLE_JWT = {
    **SIMPLE_JWT,
    "SIGNING_KEY": JWT_SIGNING_KEY,
}