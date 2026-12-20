# Deploying JOZA Bloom to Google Cloud

One Compute Engine VM runs everything: Nginx (website + HTTPS), Gunicorn (API), PostgreSQL,
Redis and the Celery email worker. Domains below assume `jozabloom.com` (website) and
`api.jozabloom.com` (API) — change them in `nginx-jozabloom.conf` and `.env` if different.

## How production is actually set up

The client's Google Cloud organisation forbids public IPs on VMs (`compute.vmExternalIpAccess`),
so the live setup differs from steps 1 and 6 below:

- VM `jozabloom` (europe-west2-b) has **no public IP**. Admin access: `gcloud compute ssh jozabloom
  --zone=europe-west2-b --tunnel-through-iap`.
- Outbound internet (apt, GitHub, PayPal, SMTP) goes through Cloud NAT `jozabloom-nat`.
- Visitors reach it through a **global external HTTPS load balancer** (`jozabloom-lb-ip`) with a
  Google-managed certificate for jozabloom.com, www.jozabloom.com and api.jozabloom.com — no certbot.
  Port 80 on the load balancer redirects to HTTPS. Health check: `GET /healthz` on the VM.
- DNS (cPanel → Zone Editor): `A` records for `jozabloom.com`, `www` and `api` → the load balancer IP.
  Leave MX / mail records untouched.

## 1. Create the VM (once)

Use the client's project, not a personal one:

```bash
gcloud auth login                          # the account the client invited
gcloud config set project <CLIENT_PROJECT_ID>
gcloud services enable compute.googleapis.com

# Static IP so DNS never has to change
gcloud compute addresses create jozabloom-ip --region=europe-west2

gcloud compute instances create jozabloom \
  --zone=europe-west2-b \
  --machine-type=e2-medium \
  --image-family=ubuntu-2404-lts-amd64 --image-project=ubuntu-os-cloud \
  --boot-disk-size=30GB --boot-disk-type=pd-balanced \
  --address=jozabloom-ip \
  --tags=http-server,https-server

gcloud compute firewall-rules create allow-http-https \
  --allow=tcp:80,tcp:443 --target-tags=http-server,https-server   # skip if it already exists

gcloud compute addresses describe jozabloom-ip --region=europe-west2 --format='value(address)'
```

`e2-medium` (2 vCPU, 4 GB) in London is roughly £25/month. Building the website needs
memory; on a smaller machine add swap first.

## 2. Point DNS at the static IP

At the domain registrar, create `A` records for `jozabloom.com`, `www.jozabloom.com` and
`api.jozabloom.com` → the static IP. This can be done now; certificates (step 6) need it.

## 3. Set up the server

```bash
gcloud compute ssh jozabloom --zone=europe-west2-b
curl -fsSL https://raw.githubusercontent.com/Fazzy01/jozabloom-be/main/deploy/setup_server.sh -o setup_server.sh
sudo bash setup_server.sh
```

(If the backend repo is private, copy the script up instead:
`gcloud compute scp deploy/setup_server.sh jozabloom:~ --zone=europe-west2-b`.)

The first run stops at **Code** and prints two public keys. Add each as a **read-only Deploy
key** on GitHub (repo → Settings → Deploy keys): the `be` key on `jozabloom-be`, the `fe` key on
`jozabloom`. Then run `sudo bash setup_server.sh` again — it carries on from there.

## 4. Configuration

```bash
sudo -u jozabloom cp /srv/jozabloom/be/deploy/env.production.example /srv/jozabloom/be/.env
sudo -u jozabloom nano /srv/jozabloom/be/.env       # fill every value
sudo chmod 600 /srv/jozabloom/be/.env
sudo cat /root/jozabloom_db_password /root/jozabloom_redis_password   # for DB_PASSWORD / REDIS_PASSWORD

echo "VITE_API_URL=https://api.jozabloom.com/api/v1" | sudo -u jozabloom tee /srv/jozabloom/fe/.env.production
```

## 5. Nginx and first deploy

```bash
sudo cp /srv/jozabloom/be/deploy/nginx-jozabloom.conf /etc/nginx/sites-available/jozabloom
sudo ln -sf /etc/nginx/sites-available/jozabloom /etc/nginx/sites-enabled/jozabloom
sudo rm -f /etc/nginx/sites-enabled/default
sudo bash /srv/jozabloom/be/deploy/deploy.sh
```

## 6. HTTPS

Once DNS resolves to the VM (`ping api.jozabloom.com` shows the static IP):

```bash
sudo certbot --nginx -d jozabloom.com -d www.jozabloom.com -d api.jozabloom.com \
  --redirect --agree-tos -m <client email>
```

Certificates renew automatically. Until this step the API answers with HTTPS redirects
(`DEBUG=0`), so test the site only after it.

## 7. PayPal webhook

developer.paypal.com → the app → **Add webhook** → `https://api.jozabloom.com/api/v1/shop/paypal-webhook/`,
events `CHECKOUT.ORDER.APPROVED`, `PAYMENT.CAPTURE.COMPLETED`, `PAYMENT.CAPTURE.DENIED`,
`PAYMENT.CAPTURE.DECLINED`. Put its ID in `PAYPAL_WEBHOOK_ID`, then
`sudo systemctl restart jozabloom-api`.

Run the sandbox checklist on the live server (pay, card, cancel, close-tab-after-approving).
Only then switch to the live keys + a live webhook + `PAYPAL_MODE=live`.

## Everyday

| Task | Command |
|---|---|
| Deploy latest code (after `git push`) | `sudo bash /srv/jozabloom/be/deploy/deploy.sh` |
| API logs | `sudo journalctl -u jozabloom-api -f` |
| Email worker logs | `sudo journalctl -u jozabloom-celery -f` |
| Restart after editing `.env` | `sudo systemctl restart jozabloom-api jozabloom-celery` |
| Django shell | `cd /srv/jozabloom/be && sudo -u jozabloom venv/bin/python manage.py shell` |

## Backups

Daily disk snapshots (keeps 14 days):

```bash
gcloud compute resource-policies create snapshot-schedule jozabloom-daily \
  --region=europe-west2 --daily-schedule --start-time=03:00 --max-retention-days=14
gcloud compute disks add-resource-policies jozabloom --zone=europe-west2-b \
  --resource-policies=jozabloom-daily
```
