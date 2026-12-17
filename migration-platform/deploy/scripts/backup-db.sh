#!/usr/bin/env bash
# پشتیبان فشرده‌ی دیتابیس با نگهداری ۱۴ روزه. پیشنهاد: cron روزانه.
set -euo pipefail
cd "$(dirname "$0")/.."

COMPOSE="docker compose -f docker-compose.prod.yml --env-file .env.prod"
mkdir -p backups
FILE="backups/db-$(date +%Y%m%d-%H%M%S).sql.gz"

$COMPOSE exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' | gzip > "$FILE" \
  || { rm -f "$FILE"; echo "پشتیبان‌گیری ناموفق بود" >&2; exit 1; }

find backups -name 'db-*.sql.gz' -mtime +14 -delete
echo "پشتیبان ساخته شد: $FILE"
