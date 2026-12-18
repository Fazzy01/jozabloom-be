#!/usr/bin/env bash
# Pull the latest code for API + website, build, migrate and restart.
# Run on the server after every push:  sudo bash /srv/jozabloom/be/deploy/deploy.sh
set -euo pipefail

APP_USER=jozabloom
APP_DIR=/srv/jozabloom
as_app() { sudo -u "$APP_USER" bash -c "$1"; }

echo "==> API"
as_app "cd $APP_DIR/be && git pull --ff-only"
as_app "cd $APP_DIR/be && venv/bin/pip install -q -r requirements.txt"
as_app "cd $APP_DIR/be && venv/bin/python manage.py migrate --noinput"
as_app "cd $APP_DIR/be && venv/bin/python manage.py collectstatic --noinput -v 0"
as_app "cd $APP_DIR/be && venv/bin/python manage.py check --deploy --fail-level ERROR"

echo "==> Website"
as_app "cd $APP_DIR/fe && git pull --ff-only"
as_app "cd $APP_DIR/fe && npm ci --no-audit --no-fund && npm run build"

echo "==> Restart"
systemctl restart jozabloom-api jozabloom-celery
nginx -t && systemctl reload nginx

sleep 2
systemctl is-active --quiet jozabloom-api && echo "API: running" || { echo "API failed to start:"; journalctl -u jozabloom-api -n 30 --no-pager; exit 1; }
systemctl is-active --quiet jozabloom-celery && echo "Email worker: running" || echo "Email worker NOT running — check: journalctl -u jozabloom-celery -n 30"
