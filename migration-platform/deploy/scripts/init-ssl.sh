#!/usr/bin/env bash
# صدور اولین گواهی Let's Encrypt. پیش‌نیاز: رکورد DNS دامنه به IP سرور اشاره کند.
# STAGING=1 برای تست بدون مصرف سهمیه، FORCE=1 برای صدور مجدد.
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f .env.prod ] || { echo "فایل .env.prod وجود ندارد." >&2; exit 1; }
env_get() { grep -E "^$1=" .env.prod | tail -n1 | cut -d= -f2- || true; }

DOMAIN="$(env_get DOMAIN)"
EMAIL="$(env_get LETSENCRYPT_EMAIL)"
: "${DOMAIN:?DOMAIN در .env.prod تنظیم نشده}" "${EMAIL:?LETSENCRYPT_EMAIL تنظیم نشده}"

COMPOSE="docker compose -f docker-compose.prod.yml --env-file .env.prod"
STAGING_ARG=""
[ "${STAGING:-0}" = "1" ] && STAGING_ARG="--staging"

if [ "${FORCE:-0}" != "1" ] && \
   $COMPOSE run --rm --entrypoint sh certbot -c "test -f /etc/letsencrypt/renewal/${DOMAIN}.conf"; then
  echo "گواهی از قبل صادر شده است (برای صدور مجدد FORCE=1)."
  exit 0
fi

echo "==> ساخت گواهی موقت تا Nginx بتواند بالا بیاید"
$COMPOSE run --rm --entrypoint sh certbot -c "
  rm -rf /etc/letsencrypt/live/${DOMAIN} /etc/letsencrypt/archive/${DOMAIN} \
         /etc/letsencrypt/renewal/${DOMAIN}.conf &&
  mkdir -p /etc/letsencrypt/live/${DOMAIN} &&
  openssl req -x509 -nodes -newkey rsa:2048 -days 1 \
    -keyout /etc/letsencrypt/live/${DOMAIN}/privkey.pem \
    -out /etc/letsencrypt/live/${DOMAIN}/fullchain.pem -subj '/CN=localhost'"

echo "==> راه‌اندازی Nginx"
$COMPOSE up -d --build nginx

echo "==> حذف گواهی موقت و درخواست گواهی واقعی"
$COMPOSE run --rm --entrypoint sh certbot -c "
  rm -rf /etc/letsencrypt/live/${DOMAIN} /etc/letsencrypt/archive/${DOMAIN} \
         /etc/letsencrypt/renewal/${DOMAIN}.conf"

# shellcheck disable=SC2086
$COMPOSE run --rm --entrypoint certbot certbot certonly --webroot -w /var/www/certbot \
  -d "${DOMAIN}" --email "${EMAIL}" --rsa-key-size 4096 --agree-tos --non-interactive ${STAGING_ARG}

$COMPOSE exec nginx nginx -s reload
echo "گواهی آماده شد. حالا ./scripts/deploy.sh را اجرا کنید."
