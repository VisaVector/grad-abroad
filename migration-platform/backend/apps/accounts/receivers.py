from django.dispatch import receiver

from . import services
from .signals import user_registered


@receiver(user_registered)
def send_verification_email_on_registration(sender, user, **kwargs):
    services.send_verification_email(user=user)
