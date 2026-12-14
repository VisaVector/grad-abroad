#!/usr/bin/env python3
"""
اعمال تسک‌های ۱ تا ۳ روی اسکلت پروژه.
اجرا از ریشه پروژه:  python apply_tasks_1_3.py
"""
from pathlib import Path
from textwrap import dedent

FILES: dict[str, str] = {}


def add(path: str, content: str) -> None:
    FILES[path] = dedent(content).lstrip("\n")


# ======================================================================
# تسک ۱: محیط توسعه، کیفیت کد، همکاری تیمی
# ======================================================================
add(".pre-commit-config.yaml", '''
    repos:
      - repo: https://github.com/pre-commit/pre-commit-hooks
        rev: v4.6.0
        hooks:
          - id: end-of-file-fixer
          - id: trailing-whitespace
          - id: check-yaml
          - id: check-added-large-files
      - repo: https://github.com/astral-sh/ruff-pre-commit
        rev: v0.4.10
        hooks:
          - id: ruff
            args: [--fix]
          - id: ruff-format
''')

add("backend/ruff.toml", '''
    line-length = 100
    target-version = "py312"
    force-exclude = true
    extend-exclude = ["migrations"]

    [lint]
    select = ["E", "F", "I", "B"]

    [lint.isort]
    known-first-party = ["apps", "config"]
''')

add("CONTRIBUTING.md", '''
    # راهنمای مشارکت

    ## شاخه‌ها
    - `main`: نسخه پایدار و قابل تحویل (محافظت‌شده، فقط از طریق PR)
    - `develop`: شاخه یکپارچه‌سازی؛ همه feature ها به آن merge می‌شوند
    - `feature/<شماره-تسک>-<نام-کوتاه>`: مثل `feature/04-catalog-models`
    - `fix/<نام-کوتاه>`: برای رفع باگ

    ## کامیت (Conventional Commits)
    `feat(guides): add publish_guide service`
    نوع‌ها: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`
    اسکوپ = نام اپ (`common`, `accounts`, `catalog`, `guides`, ...)

    ## Pull Request
    - هدف PR شاخه `develop` است.
    - حداقل ۱ بازبین (عضو دیگر تیم) و CI سبز.
    - هر PR به یک تسک/issue وصل باشد (`Closes #12`).

    ## تعریف Done
    - [ ] تست نوشته شده و سبز است
    - [ ] `ruff check .` بدون خطا
    - [ ] migration (در صورت تغییر مدل) commit شده
    - [ ] endpoint جدید در Swagger دیده می‌شود
    - [ ] code review انجام شده

    ## قوانین معماری (خلاصه ADR-001)
    1. View و Serializer منطق کسب‌وکار ندارند.
    2. نوشتن فقط در `services.py`، خواندن پیچیده فقط در `selectors.py`.
    3. وابستگی اپ‌ها: `guides -> catalog -> common` و `accounts` مستقل. بدون چرخه.
    4. FK بین اپ‌ها با string reference: `"catalog.Country"`.
    5. هر سیستم خارجی فقط از طریق Adapter.

    ## قرارداد نام‌گذاری
    - services: فعل + اسم، با آرگومان keyword-only: `publish_guide(*, guide)`
    - selectors: `list_...`, `get_...`, `search_...`
    - خطای دامنه: زیرکلاس `DomainError` با `default_code` یکتا (snake_case)

    ## اجرای محلی
    ```bash
    pip install pre-commit && pre-commit install
    cd backend && pytest && ruff check .
    ```
''')

add(".github/pull_request_template.md", '''
    ## توضیح
    <!-- چه چیزی و چرا -->

    ## تسک / Issue
    Closes #

    ## چک‌لیست
    - [ ] تست اضافه یا به‌روز شد
    - [ ] `ruff check .` و `pytest` سبز است
    - [ ] migration لازم commit شد
    - [ ] منطق کسب‌وکار فقط در services/selectors است
    - [ ] Swagger / قرارداد API به‌روز شد (در صورت تغییر endpoint)
''')

add(".github/ISSUE_TEMPLATE/task.md", '''
    ---
    name: تسک بک‌اند
    about: یک تسک از فهرست تسک‌های بک‌اند
    labels: backend
    ---

    **شماره تسک:**
    **فاز:**
    **اپ مرتبط:**
    **Use caseهای مرتبط:**

    ## جزئیات فیچر
    -

    ## معیار پذیرش
    - [ ]
    - [ ] تست
    - [ ] مستندات Swagger
''')

# ======================================================================
# تسک ۲: هسته مشترک (common)
# ======================================================================
add("backend/apps/common/exceptions.py", '''
    from rest_framework import status
    from rest_framework.exceptions import ValidationError
    from rest_framework.response import Response
    from rest_framework.views import exception_handler as drf_exception_handler

    # فرمت یکسان همه خطاهای API:
    #   {"code": "...", "detail": "پیام قابل نمایش", "errors": {"field": ["..."]}}

    _CODE_BY_STATUS = {
        400: "bad_request",
        401: "not_authenticated",
        403: "permission_denied",
        404: "not_found",
        405: "method_not_allowed",
        415: "unsupported_media_type",
        429: "throttled",
    }


    class DomainError(Exception):
        """خطای قانون کسب‌وکار. در services پرتاب می‌شود و به پاسخ HTTP تبدیل می‌شود.

        هر زیرکلاس باید default_code یکتا داشته باشد تا فرانت بتواند روی آن شرط بگذارد.
        برای وضعیت‌های دیگر (مثلاً 409) status_code را override کنید.
        """

        default_message = "قانون کسب‌وکار نقض شد."
        default_code = "domain_error"
        status_code = status.HTTP_400_BAD_REQUEST

        def __init__(self, message: str | None = None, code: str | None = None):
            self.message = message or self.default_message
            self.code = code or self.default_code
            super().__init__(self.message)


    def _error_body(code: str, detail: str, errors=None) -> dict:
        return {"code": code, "detail": detail, "errors": errors or {}}


    def api_exception_handler(exc, context):
        if isinstance(exc, DomainError):
            return Response(_error_body(exc.code, exc.message), status=exc.status_code)

        response = drf_exception_handler(exc, context)
        if response is None:
            return None  # خطای 500 به Django سپرده می‌شود

        if isinstance(exc, ValidationError):
            errors = response.data
            if isinstance(errors, list):
                errors = {"non_field_errors": errors}
            response.data = _error_body(
                "validation_error", "داده‌های ورودی نامعتبر است.", errors
            )
            return response

        codes = exc.get_codes() if hasattr(exc, "get_codes") else None
        code = codes if isinstance(codes, str) else _CODE_BY_STATUS.get(response.status_code, "error")
        detail = response.data.get("detail", "") if isinstance(response.data, dict) else ""
        response.data = _error_body(code, str(detail))
        return response
''')

add("backend/apps/common/tests/__init__.py", "")

add("backend/apps/common/tests/test_exceptions.py", '''
    from rest_framework import serializers
    from rest_framework.exceptions import NotFound, PermissionDenied
    from rest_framework.test import APIRequestFactory
    from rest_framework.views import APIView

    from apps.common.exceptions import DomainError


    class RuleBroken(DomainError):
        default_message = "قانون نقض شد."
        default_code = "rule_broken"


    class Conflict(DomainError):
        default_code = "conflict"
        status_code = 409


    def call(exc):
        class V(APIView):
            authentication_classes: list = []
            permission_classes: list = []

            def get(self, request):
                raise exc

        return V.as_view()(APIRequestFactory().get("/x/"))


    def test_domain_error_returns_400_with_code():
        r = call(RuleBroken())
        assert r.status_code == 400
        assert r.data == {"code": "rule_broken", "detail": "قانون نقض شد.", "errors": {}}


    def test_domain_error_custom_message_and_status():
        r = call(Conflict("تکراری است"))
        assert r.status_code == 409
        assert r.data["code"] == "conflict"
        assert r.data["detail"] == "تکراری است"


    def test_validation_error_dict_goes_to_errors():
        r = call(serializers.ValidationError({"title": ["required"]}))
        assert r.status_code == 400
        assert r.data["code"] == "validation_error"
        assert r.data["errors"] == {"title": ["required"]}


    def test_validation_error_list_becomes_non_field_errors():
        r = call(serializers.ValidationError(["bad"]))
        assert r.data["errors"] == {"non_field_errors": ["bad"]}


    def test_not_found_has_uniform_shape():
        r = call(NotFound())
        assert r.status_code == 404
        assert r.data["code"] == "not_found"
        assert set(r.data) == {"code", "detail", "errors"}


    def test_permission_denied_has_uniform_shape():
        r = call(PermissionDenied())
        assert r.status_code == 403
        assert r.data["code"] == "permission_denied"
''')

add("backend/apps/common/tests/test_permissions.py", '''
    from types import SimpleNamespace

    import pytest

    from apps.common.permissions import IsContentAdmin, IsOwner


    def request_for(**user_attrs):
        return SimpleNamespace(user=SimpleNamespace(**user_attrs))


    @pytest.mark.parametrize(
        ("attrs", "expected"),
        [
            ({"is_authenticated": False, "is_staff": False, "is_superuser": False}, False),
            ({"is_authenticated": True, "is_staff": False, "is_superuser": False}, False),
            ({"is_authenticated": True, "is_staff": True, "is_superuser": False}, True),
            ({"is_authenticated": True, "is_staff": False, "is_superuser": True}, True),
        ],
    )
    def test_is_content_admin(attrs, expected):
        assert IsContentAdmin().has_permission(request_for(**attrs), view=None) is expected


    def test_is_owner_matches_user_id():
        req = request_for(id=1)
        assert IsOwner().has_object_permission(req, None, SimpleNamespace(user_id=1))
        assert not IsOwner().has_object_permission(req, None, SimpleNamespace(user_id=2))
        assert not IsOwner().has_object_permission(req, None, SimpleNamespace())
''')

add("backend/apps/common/tests/test_models.py", '''
    from apps.common.models import PublishableModel


    class Article(PublishableModel):
        class Meta:
            app_label = "common"
            managed = False


    def test_new_publishable_is_draft():
        a = Article()
        assert a.status == PublishableModel.Status.DRAFT
        assert a.published_at is None
        assert not a.is_published


    def test_mark_published_sets_status_and_keeps_first_date():
        a = Article()
        a._mark_published()
        first = a.published_at
        assert a.is_published
        assert first is not None
        a._mark_published()
        assert a.published_at == first
''')

# رفع import استفاده‌نشده که ruff را قرمز می‌کرد
add("backend/apps/catalog/models.py", '''
    from django.db import models  # noqa: F401

    from apps.common.models import TimeStampedModel  # noqa: F401

    # TODO (تسک ۴): Country, MigrationType, Category, FieldOfStudy, EducationLevel
    # همه از TimeStampedModel ارث‌بری کنند؛ slug یکتا، is_active و ترتیب نمایش داشته باشند.
''')

# ======================================================================
# تسک ۳: تصمیم‌ها، ماتریس ردیابی، قرارداد API
# ======================================================================
add("docs/architecture/ADR-002-open-decisions.md", '''
    # ADR-002: تصمیم‌های باز use caseها

    وضعیت: **پیشنهادی، منتظر تأیید تیم** (ستون «تصمیم نهایی» در جلسه پر شود)

    ## دستور جلسه (۶۰ تا ۹۰ دقیقه)
    1. تعیین نسخه مرجع use case (۱۰ دقیقه)
    2. بررسی هر تصمیم جدول زیر؛ حداکثر ۱۰ دقیقه برای هر مورد
    3. نگاشت use caseها به اپ و تسک (ماتریس ردیابی)
    4. مرور پیش‌نویس قرارداد API با نماینده فرانت
    5. ساخت issueها و تقسیم مالکیت اپ‌ها

    ## تصمیم‌ها
    | # | موضوع | گزینه‌ها | پیشنهاد | اثر روی تسک‌ها | تصمیم نهایی |
    |---|---|---|---|---|---|
    | D1 | نسخه مرجع use case | A / B / ادغام | **ادغام**: ساختار A (۵ زیرسیستم، قابل نگاشت به اپ) به‌عنوان اسکلت، و use caseهای B که در A نیستند (مثل نهادها/دانشگاه‌ها) اضافه شوند. خروجی: نسخه v0.2 | همه | |
    | D2 | مالک «مدیریت درخواست‌های مشاوره» | ادمین (A) / مشاور (B) | **ترکیبی**: ادمین دید کامل دارد و تخصیص می‌دهد؛ مشاور فقط درخواست‌های تخصیص‌یافته به خودش را تأیید/انجام/رد می‌کند | ۱۴، ۱۸، ۱۹ | |
    | D3 | نقش Guest و Anonymous | دو نقش / یک نقش | **ادغام**: Guest یعنی کاربر احرازهویت‌نشده و ذخیره نمی‌شود. نقش‌های ذخیره‌شده فقط `user`، `advisor`، `admin` | ۱۳، ۱۴ | |
    | D4 | الزام مدارک در ثبت‌نام | الزامی / اختیاری | **اختیاری**: ثبت‌نام فقط ایمیل و رمز؛ مدارک بعداً و فقط در مرحله‌ای از درخواست مشاوره که پکیج لازم بداند الزامی می‌شود (کاهش اصطکاک و حریم خصوصی) | ۱۳، ۲۰ | |
    | D5 | رابطه extend بدون مقصد در A | اتصال / تبدیل / حذف | بعد از دیدن نمودار: هر extend باید use case پایه و شرط داشته باشد. اگر ندارد، یا به use case پایه وصل شود یا به use case مستقل تبدیل شود | ۳ | |
    | D6 | قرارداد درگاه پرداخت | — | زرین‌پال: request، redirect، callback، verify. وضعیت‌ها `pending/paid/failed`، کلید idempotency یکتا، انتقال فقط رو به جلو، استرداد در نسخه اول دستی توسط ادمین | ۲۱ | |
    | D7 | رابطه Guide با رشته و مقطع | فیلد مستقیم / M2M | **M2M اختیاری** به `FieldOfStudy` و `EducationLevel` (یک راهنما می‌تواند چند رشته/مقطع را پوشش دهد). لازمه فیلتر رشته و مقطع در تسک ۹ | ۴، ۶، ۹ | |
    | D8 | احراز هویت | JWT / Session | **JWT (SimpleJWT)** با blacklist، چون فرانت جداست | ۱۳ | |

    ## نکته
    پیشنهادها بر اساس خلاصه مستندات نوشته شده‌اند. جزئیات نمودار use caseها را تیم باید با متن اصلی تطبیق دهد.
''')

add("docs/use-cases/traceability.md", '''
    # ماتریس ردیابی Use Case به اپ و تسک

    ## نگاشت کلی اپ به تسک
    | اپ | تسک‌ها | فاز |
    |---|---|---|
    | common | ۲ | ۰ |
    | catalog | ۴، ۵ | ۱ (MVP) |
    | guides | ۶ تا ۱۰ | ۱ (MVP) |
    | accounts | ۱۳، ۱۴ | ۲ |
    | notifications (در common یا اپ جدا) | ۱۵ | ۲ |
    | institutions | ۱۶ | ۳ |
    | blog | ۱۷ | ۳ |
    | consulting | ۱۸، ۱۹ | ۴ |
    | documents | ۲۰ | ۴ |
    | payments | ۲۱ | ۵ |
    | AI adapter (consulting/adapters) | ۲۲ | ۵ |

    ## جدول use caseها (در جلسه پر شود)
    | UC | عنوان | منبع (A/B/هر دو) | زیرسیستم | اپ | تسک | اولویت | Issue |
    |---|---|---|---|---|---|---|---|
    | | | | | | | | |

    ## ساخت issue ها به‌صورت گروهی (اختیاری)
    ```bash
    gh issue create --title "UC-XX: عنوان" --label backend --body "اپ: guides | تسک: 10"
    ```
''')

add("docs/architecture/api-contract/v1-draft.md", '''
    # قرارداد API نسخه ۱ (پیش‌نویس)

    ## قراردادهای عمومی
    - Base URL: `/api/v1/` ، فرمت JSON با UTF-8
    - زمان‌ها: ISO-8601 همراه offset منطقه Asia/Tehran؛ تبدیل به تاریخ شمسی با فرانت
    - آدرس منابع با `slug` است، نه id
    - عموم فقط محتوای `published` را می‌بینند
    - احراز هویت (فاز ۲): هدر `Authorization: Bearer <access_token>`
    - صفحه‌بندی: `?page=1&page_size=20` (حداکثر ۱۰۰)

    ```json
    { "count": 42, "next": "…?page=2", "previous": null, "results": [] }
    ```

    - فرمت یکسان خطا:

    ```json
    { "code": "validation_error", "detail": "داده‌های ورودی نامعتبر است.", "errors": { "title": ["…"] } }
    ```

    کدهای رایج: `validation_error`, `not_found`, `permission_denied`, `not_authenticated`,
    `throttled` و کدهای دامنه مثل `guide_has_no_source`.

    ## MVP: catalog (فقط‌خواندنی، فقط موارد فعال)
    | متد | مسیر | توضیح |
    |---|---|---|
    | GET | `/catalog/countries/` | لیست کشورها |
    | GET | `/catalog/migration-types/` | کاری / تحصیلی |
    | GET | `/catalog/categories/` | دسته‌ها |
    | GET | `/catalog/fields-of-study/` | رشته‌ها |
    | GET | `/catalog/education-levels/` | مقاطع |

    نمونه آیتم:
    ```json
    { "slug": "germany", "name": "آلمان", "iso_code": "DE" }
    ```

    ## MVP: guides
    | متد | مسیر | توضیح |
    |---|---|---|
    | GET | `/guides/` | لیست با فیلتر، جستجو و مرتب‌سازی |
    | GET | `/guides/{slug}/` | جزئیات |

    پارامترهای لیست (همه اختیاری، مقدار فیلترها slug است):
    `country`, `migration_type`, `category`, `field_of_study`, `education_level`,
    `content_type` (`official` یا `experience`), `q` (جستجوی متنی),
    `ordering` (`-published_at`, `-last_verified_at`, `title`), `page`, `page_size`

    آیتم لیست:
    ```json
    {
      "slug": "study-in-germany-master",
      "title": "تحصیل ارشد در آلمان",
      "summary": "…",
      "country": { "slug": "germany", "name": "آلمان" },
      "category": { "slug": "admission", "name": "پذیرش" },
      "migration_type": { "slug": "study", "name": "تحصیلی" },
      "content_type": "official",
      "last_verified_at": "2025-01-20T10:00:00+03:30",
      "published_at": "2025-01-10T09:00:00+03:30"
    }
    ```

    جزئیات = همه فیلدهای بالا به‌علاوه:
    ```json
    {
      "body": "…",
      "fields_of_study": [{ "slug": "computer-engineering", "name": "مهندسی کامپیوتر" }],
      "education_levels": [{ "slug": "master", "name": "کارشناسی ارشد" }],
      "steps": [{ "order": 1, "title": "…", "description": "…" }],
      "sources": [
        { "title": "…", "url": "https://…", "publisher": "DAAD", "accessed_at": "2025-01-15" }
      ]
    }
    ```

    ## فاز ۲: auth و accounts (پیش‌نویس، وابسته به D3 و D8)
    | متد | مسیر |
    |---|---|
    | POST | `/accounts/register/` |
    | POST | `/accounts/token/` (ورود) |
    | POST | `/accounts/token/refresh/` |
    | POST | `/accounts/logout/` |
    | POST | `/accounts/password/change/` ، `/password/reset/` ، `/password/reset/confirm/` |
    | POST | `/accounts/verify-email/` |
    | GET/PATCH/DELETE | `/accounts/me/` |

    ## بعد از MVP (فقط نام، بعد از تصمیم‌های ADR-002 کامل می‌شود)
    `institutions/`, `blog/`, `consulting/` (advisors, packages, requests, availability),
    `documents/`, `payments/` (initiate, callback)
''')


def main() -> None:
    root = Path(".")
    if not (root / "backend" / "manage.py").exists():
        raise SystemExit("این اسکریپت را از ریشه پروژه (migration-platform) اجرا کنید.")
    for rel, content in FILES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        print(f"  [write] {rel}")
    print(f"\nانجام شد: {len(FILES)} فایل.")


if __name__ == "__main__":
    main()