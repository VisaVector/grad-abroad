# Migration Platform

راهنمای مهاجرت کاری و تحصیلی — پروژه آزمایشگاه مهندسی نرم‌افزار، دانشگاه بوعلی سینا.

## معماری
Client/Server (API-first) + Modular Monolith + Layered + DDD-Lite.
جزئیات: `docs/architecture/ADR-001.md`

## اجرای سریع (بک‌اند)
```bash
cp .env.example .env
docker compose up -d db
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements/dev.txt
export $(grep -v '^#' ../.env | xargs)
python manage.py makemigrations accounts catalog guides
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
- Admin:  http://localhost:8000/admin/
- API docs: http://localhost:8000/api/docs/

## فرانت‌اند
```bash
npx create-next-app@latest frontend --typescript --tailwind --app
```
