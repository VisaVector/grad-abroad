from .base import *  # noqa: F401,F403

DEBUG = False
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = False  # پشت reverse proxy: در صورت نیاز فعال شود
SECURE_CONTENT_TYPE_NOSNIFF = True
