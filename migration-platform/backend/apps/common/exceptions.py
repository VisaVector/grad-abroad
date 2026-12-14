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
