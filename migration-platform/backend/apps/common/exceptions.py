from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


class DomainError(Exception):
    """خطای قانون کسب‌وکار؛ در لایه services بالا می‌آید."""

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
