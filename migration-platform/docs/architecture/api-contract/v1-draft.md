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
