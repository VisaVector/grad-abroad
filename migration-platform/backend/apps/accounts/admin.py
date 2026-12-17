
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from apps.common.exceptions import DomainError

import datetime


from . import services
from .models import Profile, Role, User


def _role_action(role: str, label: str):
    @admin.action(description=label, permissions=["change"])
    def action(modeladmin, request, queryset):
        done = 0
        for user in queryset:
            try:
                services.change_role(actor=request.user, user=user, new_role=role)
                done += 1
            except DomainError as exc:
                modeladmin.message_user(request, f"{user}: {exc}", level=messages.ERROR)
        if done:
            modeladmin.message_user(request, f"نقش {done} کاربر تغییر کرد.", level=messages.SUCCESS)

    action.__name__ = f"set_role_{role}"
    return action


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    extra = 0
    max_num = 1


_add_fields = list(DjangoUserAdmin.add_fieldsets[0][1]["fields"])
_add_fields.insert(1, "email")


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("email", "username", "role", "is_active", "email_verified", "date_joined")
    list_filter = ("role", "is_active", "is_staff", "is_superuser")
    search_fields = ("email", "username", "first_name", "last_name")
    ordering = ("-date_joined",)
    inlines = [ProfileInline]
    readonly_fields = ("role", "email_verified_at", "last_login", "date_joined")
    fieldsets = DjangoUserAdmin.fieldsets + (("نقش و تأیید ایمیل", {"fields": ("role", "email_verified_at")}),)
    add_fieldsets = ((None, {"classes": ("wide",), "fields": tuple(_add_fields)}),)
    actions = [
        _role_action(Role.APPLICANT, "تغییر نقش به متقاضی"),
        _role_action(Role.ADVISOR, "تغییر نقش به مشاور"),
        _role_action(Role.ADMIN, "تغییر نقش به مدیر"),
    ]

    @admin.display(boolean=True, description="ایمیل تأییدشده")
    def email_verified(self, obj: User) -> bool:
        return obj.is_email_verified
