#!/usr/bin/env bash
# استقرار/به‌روزرسانی. ایمیج‌ها با هش commit برچسب می‌خورند تا rollback ممکن باشد:
#   IMAGE_TAG=<برچسب قبلی> ./scripts/deploy.sh
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f .env.prod ] || { echo "فایل .env.prod وجود ندارد." >&2; exit 1; }

export IMAGE_TAG="${IMAGE_TAG:-$(git rev-parse --short HEAD 2>/dev/null || echo latest)}"
COMPOSE="docker compose -f docker-compose.prod.yml --env-file .env.prod"
echo "==> نسخه‌ی استقرار: ${IMAGE_TAG}"

if [ "${SKIP_BACKUP:-0}" != "1" ] && [ -n "$($COMPOSE ps -q --status running db 2>/dev/null)" ]; then
  ./scripts/backup-db.sh
fi

$COMPOSE build backend
$COMPOSE up -d db --wait
$COMPOSE run --rm backend python manage.py migrate --noinput
$COMPOSE run --rm backend python manage.py collectstatic --noinput
$COMPOSE run --rm backend python manage.py check --deploy
$COMPOSE run --rm backend python manage.py ensure_superuser

$COMPOSE up -d --remove-orphans --wait --wait-timeout 120
$COMPOSE ps

DOMAIN="$(grep -E '^DOMAIN=' .env.prod | tail -n1 | cut -d= -f2-)"
if curl -fsS "https://${DOMAIN}/api/health/" >/dev/null; then
  echo "==> سلامت‌سنجی عمومی موفق بود."
else
  echo "!! سلامت‌سنجی از بیرون ناموفق بود (DNS/گواهی را بررسی کنید)." >&2
fi
