from django.contrib.auth.backends import ModelBackend

from .models import User


class EmailBackend(ModelBackend):
    """ورود با ایمیل (بدون حساسیت به حروف). نام کاربری فقط برای ادمین جنگو است."""

    def authenticate(self, request, email=None, password=None, **kwargs):
        email = (email or "").strip()
        if not email or password is None:
            return None
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            User().set_password(password)  # زمان پاسخ را برای ایمیل ناموجود هم‌سطح می‌کند
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
