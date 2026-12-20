#!/usr/bin/env bash
# One-time setup of a fresh Ubuntu 24.04 VM for JOZA Bloom (API + website on one machine).
# Run as a sudo-capable user:  sudo bash setup_server.sh
# Safe to re-run: every step checks before it changes anything.
set -euo pipefail

APP_USER=jozabloom
APP_DIR=/srv/jozabloom
# SSH host aliases (set up below) so each repo uses its own read-only deploy key.
BE_REPO=git@github-be:Fazzy01/jozabloom-be.git
FE_REPO=git@github-fe:Fazzy01/jozabloom.git
DB_NAME=joza_bloom_db
DB_USER=joza_bloom

echo "==> System packages"
apt-get update
apt-get install -y python3 python3-venv python3-dev build-essential libpq-dev libmagic1 \
  postgresql redis-server nginx certbot python3-certbot-nginx git curl ufw

# Node 22 (Vite 8 needs Node >= 20.19; Ubuntu's own nodejs is too old)
if ! command -v node >/dev/null || [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 22 ]; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
  apt-get install -y nodejs
fi

echo "==> Firewall (SSH + HTTP/HTTPS only)"
ufw allow OpenSSH
ufw allow 'Nginx Full'
ufw --force enable

echo "==> App user and folders"
id -u "$APP_USER" >/dev/null 2>&1 || adduser --system --group --home "$APP_DIR" --shell /bin/bash "$APP_USER"
mkdir -p "$APP_DIR"
chown "$APP_USER:$APP_USER" "$APP_DIR"
# Nginx (www-data) must be able to read the built site, static files and media.
chmod 755 "$APP_DIR"

echo "==> GitHub deploy keys (read-only, one per repo)"
SSH_DIR="$APP_DIR/.ssh"
sudo -u "$APP_USER" mkdir -p "$SSH_DIR" && chmod 700 "$SSH_DIR"
for repo in be fe; do
  [ -f "$SSH_DIR/deploy_$repo" ] || sudo -u "$APP_USER" ssh-keygen -q -t ed25519 -N "" -C "jozabloom-$repo-deploy" -f "$SSH_DIR/deploy_$repo"
done
sudo -u "$APP_USER" tee "$SSH_DIR/config" >/dev/null <<SSHCONF
Host github-be
  HostName github.com
  User git
  IdentityFile $SSH_DIR/deploy_be
  IdentitiesOnly yes
Host github-fe
  HostName github.com
  User git
  IdentityFile $SSH_DIR/deploy_fe
  IdentitiesOnly yes
SSHCONF
chmod 600 "$SSH_DIR/config"
# Trust GitHub's host keys (retry: the network can take a moment on a fresh VM).
for attempt in 1 2 3 4 5; do
  sudo -u "$APP_USER" bash -c "ssh-keyscan -t ed25519,rsa,ecdsa github.com > $SSH_DIR/known_hosts 2>/dev/null"
  [ -s "$SSH_DIR/known_hosts" ] && break
  sleep 3
done
[ -s "$SSH_DIR/known_hosts" ] || { echo "Could not fetch GitHub's host keys — check outbound internet (Cloud NAT)"; exit 1; }

echo "==> Code"
clone() {  # $1 = repo url, $2 = folder, $3 = key name
  [ -d "$2/.git" ] && return 0
  if ! sudo -u "$APP_USER" git clone -q "$1" "$2"; then
    echo
    echo "    Could not clone $1 — add this key as a read-only Deploy key on GitHub"
    echo "    (repo > Settings > Deploy keys > Add deploy key), then re-run this script:"
    echo
    cat "$SSH_DIR/deploy_$3.pub"
    echo
    return 1
  fi
}
CLONE_OK=1
clone "$BE_REPO" "$APP_DIR/be" be || CLONE_OK=0
clone "$FE_REPO" "$APP_DIR/fe" fe || CLONE_OK=0
[ "$CLONE_OK" = 1 ] || exit 1

echo "==> PostgreSQL"
if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='$DB_USER'" | grep -q 1; then
  DB_PASS=$(openssl rand -hex 24)
  sudo -u postgres psql -c "CREATE USER $DB_USER WITH PASSWORD '$DB_PASS';"
  sudo -u postgres psql -c "CREATE DATABASE $DB_NAME OWNER $DB_USER;"
  echo "$DB_PASS" > /root/jozabloom_db_password
  chmod 600 /root/jozabloom_db_password
  echo "    Database password saved to /root/jozabloom_db_password — copy it into $APP_DIR/be/.env"
fi

echo "==> Redis (local only, password protected)"
if ! grep -q "^requirepass" /etc/redis/redis.conf; then
  REDIS_PASS=$(openssl rand -hex 24)
  echo "requirepass $REDIS_PASS" >> /etc/redis/redis.conf
  echo "$REDIS_PASS" > /root/jozabloom_redis_password
  chmod 600 /root/jozabloom_redis_password
  echo "    Redis password saved to /root/jozabloom_redis_password — copy it into $APP_DIR/be/.env"
fi
sed -i 's/^bind .*/bind 127.0.0.1 -::1/' /etc/redis/redis.conf
systemctl enable --now redis-server
systemctl restart redis-server

echo "==> Python environment"
sudo -u "$APP_USER" bash -c "cd $APP_DIR/be && python3 -m venv venv && venv/bin/pip install -q --upgrade pip && venv/bin/pip install -q -r requirements.txt"

echo "==> Services"
cp "$APP_DIR/be/deploy/jozabloom-api.service" /etc/systemd/system/
cp "$APP_DIR/be/deploy/jozabloom-celery.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable jozabloom-api jozabloom-celery

echo "==> Daily cleanup of unused uploaded images"
cat > /etc/cron.d/jozabloom-cleanup-uploads <<EOF
30 3 * * * $APP_USER cd $APP_DIR/be && venv/bin/python manage.py cleanup_uploads >> /var/log/jozabloom/cleanup_uploads.log 2>&1
EOF
mkdir -p /var/log/jozabloom && chown "$APP_USER" /var/log/jozabloom

cat <<EOF

Setup finished. Next (see deploy/DEPLOY.md):
  1. Create $APP_DIR/be/.env           (template: deploy/env.production.example)
  2. Create $APP_DIR/fe/.env.production (VITE_API_URL=https://<api domain>/api/v1)
  3. Install the Nginx site, then run:  sudo bash $APP_DIR/be/deploy/deploy.sh
  4. Point DNS at this VM, then:        sudo certbot --nginx -d <site domain> -d www.<site domain> -d <api domain>
EOF
