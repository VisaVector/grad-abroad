from .base import *  # noqa: F401,F403

DEBUG = True
ALLOWED_HOSTS = ["*"]

SIMPLE_JWT = {
    **SIMPLE_JWT,
    "SIGNING_KEY": os.environ.get(
        "JWT_SIGNING_KEY",
        "local-dev-only-jwt-signing-key-change-before-deployment-2026",
    ),
}