from django import forms
from django.contrib import admin, messages
from django.db import models
from django.utils import timezone

from apps.common.exceptions import DomainError
from apps.guides import services
from apps.guides.freshness import needs_review_q, stale_after, up_to_date_q
from apps.guides.models import Guide, GuideStep, Source


# ------------------------------------------------------------- مراحل (inline)
class GuideStepForm(forms.ModelForm):
    class Meta:
        model = GuideStep
        fields = ("order", "title", "description")

    def _get_validation_exclusions(self):
        # یکتایی (guide, order) در دیتابیس DEFERRED است و در commit چک می‌شود. اگر فرم
        # هم فوراً آن را چک کند، جابه‌جایی دو عدد (۱↔۲) همیشه خطای «تکراری» می‌دهد.
        # تکراری‌بودن بین فرم‌های همین درخواست را GuideStepFormSet چک می‌کند.
        exclude = super()._get_validation_exclusions()
        exclude.add("order")
        return exclude


class GuideStepFormSet(forms.BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        seen: set[int] = set()
        for form in self.forms:
            data = getattr(form, "cleaned_data", None)
            if not data or data.get("DELETE"):
                continue
            order = data.get("order")
            if order is None:
                continue
            if order in seen:
                raise forms.ValidationError("ترتیب مراحل نباید تکراری باشد.")
            seen.add(order)


class GuideStepInline(admin.TabularInline):
    model = GuideStep
    form = GuideStepForm
    formset = GuideStepFormSet
    extra = 0
    fields = ("order", "title", "description")
    ordering = ("order",)
    verbose_name_plural = "مراحل نقشه راه (برای جابه‌جایی، شماره ترتیب را عوض کنید)"
    formfield_overrides = {
        models.TextField: {"widget": forms.Textarea(attrs={"rows": 3, "cols": 50})},
    }


# -------------------------------------------------------------- منابع (inline)
class SourceInline(admin.TabularInline):
    model = Source
    extra = 1
    fields = ("title", "url", "publisher", "accessed_at")
    verbose_name_plural = "منابع (برای انتشار حداقل یک منبع لازم است)"

    formfield_overrides = {
        models.URLField: {
            "assume_scheme": "https",
        },
    }

# ------------------------------------------------------------------- فیلتر
class FreshnessFilter(admin.SimpleListFilter):
    title = "تازگی اطلاعات"
    parameter_name = "freshness"

    def lookups(self, request, model_admin):
        days = stale_after().days
        return (
            ("stale", f"نیازمند بازبینی (بیش از {days} روز یا بررسی‌نشده)"),
            ("fresh", "به‌روز"),
        )

    def queryset(self, request, queryset):
        if self.value() == "stale":
            return queryset.filter(needs_review_q())
        if self.value() == "fresh":
            return queryset.filter(up_to_date_q())
        return queryset


# ------------------------------------------------------------------- راهنما
@admin.register(Guide)
class GuideAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "country",
        "category",
        "migration_type",
        "content_type",
        "status",
        "published_at",
        "last_verified_at",
        "is_up_to_date",
    )
    list_filter = (
        "status",
        FreshnessFilter,
        "country",
        "category",
        "migration_type",
        "content_type",
    )
    search_fields = ("title", "slug", "summary")
    list_select_related = ("country", "category", "migration_type")
    filter_horizontal = ("fields_of_study", "education_levels")
    inlines = (GuideStepInline, SourceInline)
    actions = ("publish_selected", "unpublish_selected", "mark_verified_selected")

    # وضعیت فقط با Action (services) تغییر می‌کند، نه با ویرایش مستقیم فیلد.
    readonly_fields = ("status", "published_at", "last_verified_at", "created_at", "updated_at")
    fieldsets = (
        (None, {"fields": ("title", "slug", "summary", "body")}),
        (
            "طبقه‌بندی",
            {
                "fields": (
                    "content_type",
                    "country",
                    "category",
                    "migration_type",
                    "fields_of_study",
                    "education_levels",
                )
            },
        ),
        ("وضعیت انتشار", {"fields": ("status", "published_at", "last_verified_at")}),
        ("اطلاعات سیستمی", {"classes": ("collapse",), "fields": ("created_at", "updated_at")}),
    )

    @admin.display(description="اطلاعات به‌روز", boolean=True)
    def is_up_to_date(self, obj: Guide):
        if not obj.is_published:
            return None  # برای پیش‌نویس مفهومی ندارد
        if obj.last_verified_at is None:
            return False
        return obj.last_verified_at >= timezone.now() - stale_after()

    # ---------------------------------------------------------- Actionها
    def _apply(self, request, queryset, service, success_text: str) -> None:
        done = 0
        for guide in queryset:
            try:
                service(guide=guide)
            except DomainError as exc:
                self.message_user(request, f"«{guide.title}»: {exc.message}", messages.ERROR)
            else:
                done += 1
        if done:
            self.message_user(request, f"{done} راهنما {success_text}.", messages.SUCCESS)

    @admin.action(description="انتشار راهنماهای انتخاب‌شده")
    def publish_selected(self, request, queryset):
        self._apply(request, queryset, services.publish_guide, "منتشر شد")

    @admin.action(description="لغو انتشار راهنماهای انتخاب‌شده")
    def unpublish_selected(self, request, queryset):
        self._apply(request, queryset, services.unpublish_guide, "به پیش‌نویس برگشت")

    @admin.action(description="ثبت تأیید اطلاعات (اکنون)")
    def mark_verified_selected(self, request, queryset):
        self._apply(request, queryset, services.mark_verified, "تأیید شد")
