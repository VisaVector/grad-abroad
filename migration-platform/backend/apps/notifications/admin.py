from django.contrib import admin, messages

from . import services
from .models import OutboxEmail


@admin.register(OutboxEmail)
class OutboxEmailAdmin(admin.ModelAdmin):
    list_display = ("to_email", "subject", "status", "attempts", "next_attempt_at", "sent_at")
    list_filter = ("status",)
    search_fields = ("to_email", "subject")
    date_hierarchy = "created_at"
    # body عمداً نمایش داده نمی‌شود (ممکن است لینک توکن‌دار داشته باشد)
    fields = (
        "to_email",
        "subject",
        "status",
        "attempts",
        "next_attempt_at",
        "sent_at",
        "last_error",
        "created_at",
        "updated_at",
    )
    actions = ["requeue_failed_emails"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_requeue_permission(self, request) -> bool:
        return request.user.has_perm("notifications.change_outboxemail")

    @admin.action(description="ارسال مجدد ایمیل‌های ناموفق", permissions=["requeue"])
    def requeue_failed_emails(self, request, queryset):
        count = services.requeue_failed(queryset=queryset)
        self.message_user(request, f"{count} ایمیل دوباره در صف قرار گرفت.", messages.SUCCESS)
