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
