#!/usr/bin/env python3
"""
ساخت اسکلت پروژه Migration Platform
معماری: Client/Server + Modular Monolith + Layered + DDD-Lite

اجرا:
    python create_structure.py                 # ساخت در ./migration-platform
    python create_structure.py -r my-folder    # مسیر دلخواه
    python create_structure.py --force         # بازنویسی فایل‌های موجود
"""
import argparse
from pathlib import Path
from textwrap import dedent

FILES: dict[str, str] = {}


def add(path: str, content: str = "") -> None:
    text = dedent(content).lstrip("\n")
    FILES[path] = text


# ----------------------------------------------------------------------
# ریشه پروژه
# ----------------------------------------------------------------------
add(".gitignore", """
    __pycache__/
    *.pyc
    .env
    .venv/
    venv/
    db.sqlite3
    staticfiles/
    .pytest_cache/
    .ruff_cache/
    node_modules/
    .next/
    .idea/
    .vscode/
""")

add(".env.example", """
    # --- Django ---
    DJANGO_SETTINGS_MODULE=config.settings.dev
    DJANGO_SECRET_KEY=change-me
    DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
    CORS_ALLOWED_ORIGINS=http://localhost:3000

    # --- Database (PostgreSQL) ---
    POSTGRES_DB=migration
    POSTGRES_USER=migration
    POSTGRES_PASSWORD=migration
    POSTGRES_HOST=localhost
    POSTGRES_PORT=5432
""")

add("README.md", """
    # Migration Platform

    راهنمای مهاجرت کاری و تحصیلی — پروژه آزمایشگاه مهندسی نرم‌افزار، دانشگاه بوعلی سینا.

    ## معماری
    Client/Server (API-first) + Modular Monolith + Layered + DDD-Lite.
    جزئیات: `docs/architecture/ADR-001.md`

    ## اجرای سریع (بک‌اند)
    ```bash
    cp .env.example .env
    docker compose up -d db
    cd backend
    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements/dev.txt
    export $(grep -v '^#' ../.env | xargs)
    python manage.py makemigrations accounts catalog guides
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver
    ```
    - Admin:  http://localhost:8000/admin/
    - API docs: http://localhost:8000/api/docs/

    ## فرانت‌اند
    ```bash
    npx create-next-app@latest frontend --typescript --tailwind --app
    ```
""")

# ----------------------------------------------------------------------
# docs
# ----------------------------------------------------------------------
add("docs/use-cases/.gitkeep")
add("docs/requirements/.gitkeep")
add("docs/architecture/api-contract/.gitkeep")
add("docs/architecture/ADR-001.md", """
    # ADR-001: معماری بک‌اند

    ## وضعیت
    پذیرفته‌شده (پیش‌نویس تیم)

    ## تصمیم
    1. Client/Server با رویکرد API-first (Next.js جدا، Django فقط REST)
    2. Modular Monolith (یک سرویس، چند اپ مستقل Django)
    3. Layered: api -> services/selectors -> models
    4. DDD-Lite: Bounded Context، زبان مشترک و Aggregate (بدون Repository جدا)
    5. Ports & Adapters فقط برای سیستم‌های خارجی (درگاه پرداخت، AI)

    ## قوانین وابستگی
    1. View و Serializer منطق کسب‌وکار ندارند.
    2. نوشتن فقط از طریق services.py، خواندن پیچیده فقط از طریق selectors.py.
    3. وابستگی اپ‌ها یک‌طرفه: guides -> catalog -> common ، accounts مستقل. بدون چرخه.
    4. FK بین اپ‌ها با string reference ("catalog.Country").
    5. هر سیستم خارجی فقط از طریق Adapter.

    ## دلایل (از مستندات)
    - NF4: VPS با 2 هسته CPU و 8GB RAM -> Microservice مناسب نیست.
    - NF11: ساختار ماژولار برای افزودن کشور/رشته جدید.
    - SWOT #11, #12: تفاوت مهارت تیم و زمان یک ترم.
    - NF8 / SWOT #21: دقت و تازگی اطلاعات -> منبع و تاریخ به‌روزرسانی در Guide.

    ## موارد باز (قبل از accounts و consulting)
    - مالک «مدیریت درخواست‌های مشاوره»: ادمین (A) یا مشاور (B)
    - ادغام نقش‌های Guest/Anonymous
    - اجباری بودن مدارک در ثبت‌نام
    - معنی رابطه extend در نسخه A
    - قرارداد درگاه پرداخت
    - نسخه مرجع رسمی (A، B یا ترکیب)
""")

# ----------------------------------------------------------------------
# frontend (placeholder)
# ----------------------------------------------------------------------
add("frontend/README.md", """
    # Frontend (Next.js + TypeScript + Tailwind)

    برای ساخت پروژه، در ریشه مخزن اجرا کنید (پوشه frontend باید خالی/غیرموجود باشد
    یا این README را قبلاً پاک کنید):

        npx create-next-app@latest frontend --typescript --tailwind --app
""")

# ----------------------------------------------------------------------
# Docker / CI
# ----------------------------------------------------------------------
add("docker-compose.yml", """
    services:
      db:
        image: postgres:16
        environment:
          POSTGRES_DB: ${POSTGRES_DB:-migration}
          POSTGRES_USER: ${POSTGRES_USER:-migration}
          POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-migration}
        ports:
          - "5432:5432"
        volumes:
          - pgdata:/var/lib/postgresql/data

      backend:
        build: ./backend
        command: python manage.py runserver 0.0.0.0:8000
        env_file: .env
        environment:
          POSTGRES_HOST: db
        volumes:
          - ./backend:/app
        ports:
          - "8000:8000"
        depends_on:
          - db

      # بعد از ساخت پروژه Next.js و نوشتن Dockerfile فرانت، این بخش را فعال کنید:
      # frontend:
      #   build: ./frontend
      #   ports:
      #     - "3000:3000"
      #   depends_on:
      #     - backend

    volumes:
      pgdata:
""")

add("docker-compose.prod.yml", """
    # تنظیمات تولید (VPS: 2 CPU / 8GB RAM)
    services:
      db:
        image: postgres:16
        restart: always
        env_file: .env
        volumes:
          - pgdata:/var/lib/postgresql/data

      backend:
        build: ./backend
        restart: always
        command: gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
        env_file: .env
        environment:
          DJANGO_SETTINGS_MODULE: config.settings.prod
          POSTGRES_HOST: db
        depends_on:
          - db

    volumes:
      pgdata:
""")

add(".github/workflows/ci.yml", """
    name: CI

    on:
      push:
        branches: [main]
      pull_request:

    jobs:
      backend:
        runs-on: ubuntu-latest
        services:
          postgres:
            image: postgres:16
            env:
              POSTGRES_DB: migration
              POSTGRES_USER: migration
              POSTGRES_PASSWORD: migration
            ports: ["5432:5432"]
            options: >-
              --health-cmd "pg_isready -U migration"
              --health-interval 5s --health-timeout 5s --health-retries 10
        env:
          DJANGO_SETTINGS_MODULE: config.settings.test
          DJANGO_SECRET_KEY: ci-secret
          POSTGRES_DB: migration
          POSTGRES_USER: migration
          POSTGRES_PASSWORD: migration
          POSTGRES_HOST: localhost
          POSTGRES_PORT: "5432"
        defaults:
          run:
            working-directory: backend
        steps:
          - uses: actions/checkout@v4
          - uses: actions/setup-python@v5
            with:
              python-version: "3.12"
              cache: pip
          - run: pip install -r requirements/dev.txt
          - run: ruff check .
          - run: python manage.py makemigrations --check --dry-run
          - run: pytest
""")

# ----------------------------------------------------------------------
# backend: ریشه
# ----------------------------------------------------------------------
add("backend/Dockerfile", """
    FROM python:3.12-slim

    ENV PYTHONDONTWRITEBYTECODE=1 \\
        PYTHONUNBUFFERED=1

    WORKDIR /app

    COPY requirements/ requirements/
    RUN pip install --no-cache-dir -r requirements/base.txt

    COPY . .

    EXPOSE 8000
    CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
""")

add("backend/manage.py", """
    #!/usr/bin/env python
    import os
    import sys


    def main():
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
        from django.core.management import execute_from_command_line

        execute_from_command_line(sys.argv)


    if __name__ == "__main__":
        main()
""")

add("backend/pytest.ini", """
    [pytest]
    DJANGO_SETTINGS_MODULE = config.settings.test
    python_files = test_*.py
    addopts = -q
""")

add("backend/ruff.toml", """
    line-length = 100
    target-version = "py312"

    [lint]
    select = ["E", "F", "I", "B"]
    exclude = ["migrations"]
""")

add("backend/requirements/base.txt", """
    Django>=5.0,<5.2
    djangorestframework>=3.15
    django-filter>=24.1
    django-cors-headers>=4.3
    drf-spectacular>=0.27
    psycopg[binary]>=3.1
    gunicorn>=22.0
""")
add("backend/requirements/dev.txt", """
    -r base.txt
    pytest>=8.0
    pytest-django>=4.8
    ruff>=0.4
""")
add("backend/requirements/prod.txt", """
    -r base.txt
""")

# ----------------------------------------------------------------------
# backend/config
# ----------------------------------------------------------------------
add("backend/config/__init__.py")
add("backend/config/settings/__init__.py")

add("backend/config/settings/base.py", """
    import os
    from pathlib import Path

    BASE_DIR = Path(__file__).resolve().parent.parent.parent


    def env(key: str, default: str = "") -> str:
        return os.environ.get(key, default)


    SECRET_KEY = env("DJANGO_SECRET_KEY", "insecure-dev-key-change-me")
    DEBUG = False
    ALLOWED_HOSTS = [h for h in env("DJANGO_ALLOWED_HOSTS").split(",") if h]

    INSTALLED_APPS = [
        "django.contrib.admin",
        "django.contrib.auth",
        "django.contrib.contenttypes",
        "django.contrib.sessions",
        "django.contrib.messages",
        "django.contrib.staticfiles",
        "django.contrib.postgres",
        # third party
        "rest_framework",
        "django_filters",
        "drf_spectacular",
        "corsheaders",
        # local apps (ترتیب وابستگی: common -> catalog -> guides ، accounts مستقل)
        "apps.common",
        "apps.accounts",
        "apps.catalog",
        "apps.guides",
    ]

    MIDDLEWARE = [
        "corsheaders.middleware.CorsMiddleware",
        "django.middleware.security.SecurityMiddleware",
        "django.contrib.sessions.middleware.SessionMiddleware",
        "django.middleware.common.CommonMiddleware",
        "django.middleware.csrf.CsrfViewMiddleware",
        "django.contrib.auth.middleware.AuthenticationMiddleware",
        "django.contrib.messages.middleware.MessageMiddleware",
        "django.middleware.clickjacking.XFrameOptionsMiddleware",
    ]

    ROOT_URLCONF = "config.urls"

    TEMPLATES = [
        {
            "BACKEND": "django.template.backends.django.DjangoTemplates",
            "DIRS": [],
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
    ASGI_APPLICATION = "config.asgi.application"

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env("POSTGRES_DB", "migration"),
            "USER": env("POSTGRES_USER", "migration"),
            "PASSWORD": env("POSTGRES_PASSWORD", "migration"),
            "HOST": env("POSTGRES_HOST", "localhost"),
            "PORT": env("POSTGRES_PORT", "5432"),
        }
    }

    AUTH_USER_MODEL = "accounts.User"

    AUTH_PASSWORD_VALIDATORS = [
        {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
        {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
        {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
        {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
    ]

    LANGUAGE_CODE = "fa"
    TIME_ZONE = "Asia/Tehran"
    USE_I18N = True
    USE_TZ = True

    STATIC_URL = "static/"
    STATIC_ROOT = BASE_DIR / "staticfiles"
    DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

    # --- DRF ---
    REST_FRAMEWORK = {
        "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
        "DEFAULT_PAGINATION_CLASS": "apps.common.pagination.StandardPagination",
        "PAGE_SIZE": 20,
        "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
        "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
        "EXCEPTION_HANDLER": "apps.common.exceptions.api_exception_handler",
    }

    SPECTACULAR_SETTINGS = {
        "TITLE": "Migration Platform API",
        "DESCRIPTION": "راهنمای مهاجرت کاری و تحصیلی",
        "VERSION": "1.0.0",
        "SERVE_INCLUDE_SCHEMA": False,
    }

    # --- CORS (فرانت Next.js) ---
    CORS_ALLOWED_ORIGINS = [
        o for o in env("CORS_ALLOWED_ORIGINS", "http://localhost:3000").split(",") if o
    ]
""")

add("backend/config/settings/dev.py", """
    from .base import *  # noqa: F401,F403

    DEBUG = True
    ALLOWED_HOSTS = ["*"]
""")

add("backend/config/settings/prod.py", """
    from .base import *  # noqa: F401,F403

    DEBUG = False
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = False  # پشت reverse proxy: در صورت نیاز فعال شود
    SECURE_CONTENT_TYPE_NOSNIFF = True
""")

add("backend/config/settings/test.py", """
    from .base import *  # noqa: F401,F403

    DEBUG = False
    PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
""")

add("backend/config/urls.py", """
    from django.contrib import admin
    from django.urls import include, path
    from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

    api_v1 = [
        path("accounts/", include("apps.accounts.api.urls")),
        path("catalog/", include("apps.catalog.api.urls")),
        path("guides/", include("apps.guides.api.urls")),
    ]

    urlpatterns = [
        path("admin/", admin.site.urls),
        path("api/v1/", include(api_v1)),
        path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
        path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    ]
""")

add("backend/config/wsgi.py", """
    import os

    from django.core.wsgi import get_wsgi_application

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")
    application = get_wsgi_application()
""")

add("backend/config/asgi.py", """
    import os

    from django.core.asgi import get_asgi_application

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")
    application = get_asgi_application()
""")

# ----------------------------------------------------------------------
# backend/apps/common  (Shared Kernel)
# ----------------------------------------------------------------------
add("backend/apps/__init__.py")
add("backend/apps/common/__init__.py")
add("backend/apps/common/apps.py", """
    from django.apps import AppConfig


    class CommonConfig(AppConfig):
        default_auto_field = "django.db.models.BigAutoField"
        name = "apps.common"
""")

add("backend/apps/common/models.py", """
    from django.db import models
    from django.utils import timezone


    class TimeStampedModel(models.Model):
        created_at = models.DateTimeField(auto_now_add=True)
        updated_at = models.DateTimeField(auto_now=True)

        class Meta:
            abstract = True


    class PublishableModel(TimeStampedModel):
        class Status(models.TextChoices):
            DRAFT = "draft", "پیش‌نویس"
            PUBLISHED = "published", "منتشرشده"

        status = models.CharField(
            max_length=12, choices=Status.choices, default=Status.DRAFT, db_index=True
        )
        published_at = models.DateTimeField(null=True, blank=True)

        class Meta:
            abstract = True

        @property
        def is_published(self) -> bool:
            return self.status == self.Status.PUBLISHED

        def _mark_published(self) -> None:
            # فقط services.py باید این متد را صدا بزند
            self.status = self.Status.PUBLISHED
            self.published_at = self.published_at or timezone.now()
""")

add("backend/apps/common/pagination.py", """
    from rest_framework.pagination import PageNumberPagination


    class StandardPagination(PageNumberPagination):
        page_size = 20
        page_size_query_param = "page_size"
        max_page_size = 100
""")

add("backend/apps/common/exceptions.py", """
    from rest_framework import status
    from rest_framework.response import Response
    from rest_framework.views import exception_handler


    class DomainError(Exception):
        \"\"\"خطای قانون کسب‌وکار؛ در لایه services بالا می‌آید.\"\"\"

        default_message = "Domain rule violated."

        def __init__(self, message: str | None = None):
            self.message = message or self.default_message
            super().__init__(self.message)


    def api_exception_handler(exc, context):
        if isinstance(exc, DomainError):
            return Response(
                {"detail": exc.message, "code": exc.__class__.__name__},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return exception_handler(exc, context)
""")

add("backend/apps/common/permissions.py", """
    from rest_framework.permissions import BasePermission


    class IsContentAdmin(BasePermission):
        def has_permission(self, request, view):
            u = request.user
            return bool(u and u.is_authenticated and (u.is_staff or u.is_superuser))


    class IsOwner(BasePermission):
        \"\"\"شیء باید فیلد `user` داشته باشد.\"\"\"

        def has_object_permission(self, request, view, obj):
            return getattr(obj, "user_id", None) == request.user.id
""")

# ----------------------------------------------------------------------
# قالب اپ‌های دامنه
# ----------------------------------------------------------------------
def make_app(name: str, cls: str, extra: dict[str, str] | None = None) -> None:
    base = f"backend/apps/{name}"

    add(f"{base}/__init__.py")
    add(f"{base}/apps.py", f"""
        from django.apps import AppConfig


        class {cls}Config(AppConfig):
            default_auto_field = "django.db.models.BigAutoField"
            name = "apps.{name}"
    """)
    add(f"{base}/admin.py", f"""
        from django.contrib import admin  # noqa: F401

        # TODO: ثبت مدل‌های {name}
    """)
    add(f"{base}/api/__init__.py")
    add(f"{base}/api/serializers.py", """
        from rest_framework import serializers  # noqa: F401

        # فقط اعتبارسنجی شکل داده؛ بدون منطق کسب‌وکار
    """)
    add(f"{base}/api/views.py", """
        from rest_framework import viewsets  # noqa: F401

        # View باریک: ورودی -> selectors/services -> خروجی
    """)
    add(f"{base}/api/urls.py", f"""
        from django.urls import path  # noqa: F401

        app_name = "{name}"

        urlpatterns: list = []
    """)
    add(f"{base}/tests/__init__.py")
    for t in ("services", "selectors", "api"):
        add(f"{base}/tests/test_{t}.py", f"# TODO: test_{t} برای {name}\n")

    for rel, content in (extra or {}).items():
        add(f"{base}/{rel}", content)


# --- accounts ---------------------------------------------------------
make_app("accounts", "Accounts", {
    "models.py": """
        from django.contrib.auth.models import AbstractUser
        from django.db import models


        class User(AbstractUser):
            \"\"\"کاربر سفارشی (از ابتدا تعریف می‌شود تا مهاجرت بعدی دردسر نشود).
            Guest ذخیره نمی‌شود؛ فقط کاربر احرازهویت‌نشده است.\"\"\"

            class Role(models.TextChoices):
                USER = "user", "کاربر"
                ADVISOR = "advisor", "مشاور"
                ADMIN = "admin", "مدیر"

            role = models.CharField(max_length=10, choices=Role.choices, default=Role.USER)
    """,
    "services.py": """
        # قوانین نوشتن accounts (ثبت‌نام، تغییر نقش، ...)
    """,
    "selectors.py": """
        # خواندن‌های accounts
    """,
})

# --- catalog ----------------------------------------------------------
make_app("catalog", "Catalog", {
    "models.py": """
        from django.db import models

        # TODO: Country, MigrationType, Category, FieldOfStudy
        # از apps.common.models.TimeStampedModel ارث‌بری کنید.
        # مثال: class Country(TimeStampedModel): name, slug, iso_code, is_active
    """,
    "services.py": """
        # قوانین نوشتن catalog (مثلاً فعال/غیرفعال کردن کشور)
    """,
    "selectors.py": """
        # خواندن‌های catalog (لیست کشورها، انواع مهاجرت، ...)
    """,
})

# --- guides -----------------------------------------------------------
make_app("guides", "Guides", {
    "models.py": """
        from django.db import models

        from apps.common.models import PublishableModel, TimeStampedModel  # noqa: F401

        # TODO:
        #   Guide (Aggregate Root): title, slug, summary, body,
        #       country -> "catalog.Country", category -> "catalog.Category",
        #       migration_type -> "catalog.MigrationType",
        #       last_verified_at   (ارث‌بری از PublishableModel)
        #   GuideStep: guide, order, title, description
        #   Source: guide, title, url, publisher, accessed_at
    """,
    "services.py": """
        from apps.common.exceptions import DomainError


        class GuideHasNoSource(DomainError):
            default_message = "راهنما بدون حداقل یک منبع قابل انتشار نیست."


        def publish_guide(guide):
            \"\"\"قانون: بدون حداقل یک Source نمی‌توان منتشر کرد.\"\"\"
            raise NotImplementedError


        def mark_verified(guide):
            \"\"\"به‌روزرسانی last_verified_at.\"\"\"
            raise NotImplementedError


        def reorder_steps(guide, ordered_step_ids):
            \"\"\"تغییر ترتیب مراحل (در یک transaction).\"\"\"
            raise NotImplementedError
    """,
    "selectors.py": """
        def list_published_guides(filters=None):
            raise NotImplementedError


        def get_published_guide(slug):
            raise NotImplementedError


        def search_guides(q: str):
            \"\"\"جستجو با PostgreSQL SearchVector.\"\"\"
            raise NotImplementedError
    """,
    "api/filters.py": """
        import django_filters  # noqa: F401

        # TODO: GuideFilter (country, migration_type, category)
    """,
})


# ----------------------------------------------------------------------
# اجرا
# ----------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="ساخت اسکلت پروژه Migration Platform")
    parser.add_argument("-r", "--root", default="migration-platform", help="مسیر ریشه پروژه")
    parser.add_argument("--force", action="store_true", help="بازنویسی فایل‌های موجود")
    args = parser.parse_args()

    root = Path(args.root)
    created = skipped = 0

    for rel, content in sorted(FILES.items()):
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and not args.force:
            skipped += 1
            print(f"  [skip]   {rel}")
            continue
        path.write_text(content, encoding="utf-8")
        created += 1
        print(f"  [create] {rel}")

    # فایل اجرایی manage.py
    manage = root / "backend" / "manage.py"
    if manage.exists():
        manage.chmod(0o755)

    print(f"\nانجام شد: {created} فایل ساخته شد، {skipped} فایل رد شد.")
    print(f"مسیر پروژه: {root.resolve()}")
    print("مرحله بعد: README.md را بخوانید و دستورات اجرای سریع را بزنید.")


if __name__ == "__main__":
    main()