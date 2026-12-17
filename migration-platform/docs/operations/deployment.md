# راهنمای استقرار MVP

## پیش‌نیاز
- VPS (۲ هسته، ۸GB) با Docker و Docker Compose v2
- رکورد DNS نوع A دامنه به IP سرور
- پورت‌های ۸۰ و ۴۴۳ باز

## استقرار اول
```bash
cd deploy
cp .env.prod.example .env.prod   # مقادیر را پر کنید
./scripts/init-ssl.sh            # (تست: STAGING=1 ./scripts/init-ssl.sh)
./scripts/deploy.sh
```
بعد از اولین deploy، `DJANGO_SUPERUSER_PASSWORD` را از `.env.prod` پاک کنید.

## به‌روزرسانی
```bash
git pull && ./scripts/deploy.sh
```

## Rollback
```bash
docker image ls migration-platform-backend     # برچسب‌های موجود
IMAGE_TAG=<برچسب قبلی> SKIP_BACKUP=1 ./scripts/deploy.sh
```
اگر migration جدید برگشت‌ناپذیر بوده، ابتدا از پشتیبان دیتابیس بازیابی کنید.

## پشتیبان‌گیری
`./scripts/backup-db.sh` (cron روزانه). بازیابی:
```bash
gunzip -c backups/<file>.sql.gz | docker compose -f docker-compose.prod.yml --env-file .env.prod exec -T db sh -c 'psql -U "$POSTGRES_USER" "$POSTGRES_DB"'
```

## لاگ‌ها و وضعیت
```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod ps
docker compose -f docker-compose.prod.yml --env-file .env.prod logs -f backend worker
```

## هشدارها
- `seed_demo_guides` هرگز در production اجرا نمی‌شود. فقط `seed_catalog` امن است.
- محدودیت‌های throttling فعلاً per-process است (۳ worker)؛ با Redis در تسک ۲۴ سراسری می‌شود.
