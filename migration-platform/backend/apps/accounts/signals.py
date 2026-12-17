from django.dispatch import Signal

# بعد از commit ثبت‌نام ارسال می‌شود. آرگومان: user
user_registered = Signal()
