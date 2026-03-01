# RaadiHotels – Production deployment (Namecheap VPS)

Optimized for **4 CPU / 8 GB RAM**, supporting **10k+ monthly users**.

## Stack

- **OS**: Ubuntu 22.04 LTS
- **App**: Python 3.12, Django 5.1.1, Gunicorn 22 (3 workers + gevent)
- **DB**: PostgreSQL 15 (psycopg3)
- **Cache / broker**: Redis 7.2
- **Reverse proxy**: NGINX (Gzip/Brotli, HTTP/2, SSL via Let's Encrypt)
- **Process manager**: systemd (restart=on-failure)

## Checklist

### 1. Server

- [ ] Create VPS (4 vCPU, 8 GB RAM)
- [ ] SSH key login, disable password auth
- [ ] `apt update && apt upgrade -y`

### 2. PostgreSQL 15

- [ ] `apt install postgresql-15 postgresql-contrib`
- [ ] Create DB and user: `createuser -P raadi && createdb -O raadi raadihotels`
- [ ] Tune: `shared_buffers`, `work_mem` (e.g. 2GB / 64MB for 8GB RAM)
- [ ] Daily backups: cron `0 2 * * * pg_dump -U raadi raadihotels | gzip > /backups/raadi_$(date +\%Y\%m\%d).sql.gz`
- [ ] Log rotation for PostgreSQL logs

### 3. Redis 7.2

- [ ] `apt install redis-server`
- [ ] Bind to 127.0.0.1, set maxmemory and eviction policy

### 4. App

- [ ] Clone repo to `/var/www/raadihotels`
- [ ] `python3.12 -m venv venv && source venv/bin/activate && pip install -r requirements.txt gunicorn gevent`
- [ ] Copy `.env.example` to `.env`, set `SECRET_KEY`, `DB_*`, `REDIS_URL`, `ALLOWED_HOSTS`, `SENDGRID_API_KEY`
- [ ] `python manage.py migrate`
- [ ] `python manage.py collectstatic --noinput`
- [ ] Create media/static dirs and set ownership to `www-data`

### 5. Gunicorn + systemd

- [ ] Copy `deploy/gunicorn.service.example` to `/etc/systemd/system/raadihotels.service`
- [ ] Adjust paths and `EnvironmentFile`
- [ ] `systemctl daemon-reload && systemctl enable --now raadihotels`

### 6. Celery

- [ ] Copy `deploy/celery.service.example` and `deploy/celery-beat.service.example` to systemd
- [ ] Enable and start: `raadihotels-celery`, `raadihotels-celery-beat`

### 7. NGINX

- [ ] `apt install nginx`
- [ ] Copy `nginx.conf.example` to `/etc/nginx/sites-available/raadihotels`, set `server_name`
- [ ] `ln -s /etc/nginx/sites-available/raadihotels /etc/nginx/sites-enabled && nginx -t && systemctl reload nginx`

### 8. SSL (Let's Encrypt)

- [ ] `apt install certbot python3-certbot-nginx`
- [ ] `certbot --nginx -d your-domain.com`
- [ ] Renewal: certbot cron or systemd timer

### 9. Security hardening (Django)

Already in `config.settings.production`:

- [x] `SECURE_SSL_REDIRECT=True`
- [x] `SECURE_HSTS_SECONDS=31536000`
- [x] `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`
- [x] `SECURE_REFERRER_POLICY="strict-origin-when-cross-origin"`

### 10. Log rotation

- [ ] `/etc/logrotate.d/raadihotels` for app logs if writing to files
- [ ] NGINX and PostgreSQL log rotation (defaults often sufficient)

### 11. Optional: pgbouncer

- [ ] For higher concurrency: install pgbouncer, use `deploy/pgbouncer.ini.example`, point Django to pgbouncer port, set `CONN_MAX_AGE=0`

### 12. Monitoring

- [ ] Health check: `curl https://your-domain.com/health/`
- [ ] Optional: set `SENTRY_DSN` for error tracking
- [ ] Optional: uptime checks (e.g. UptimeRobot) on `/health/`

## Quick run (local)

```bash
cp .env.example .env
# Edit .env: set DB_* for PostgreSQL
python -m venv venv && source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
# In another terminal: celery -A config worker -l info
# Beat: celery -A config beat -l info
```

## Docker

```bash
docker build -t raadihotels .
docker run -p 8000:8000 --env-file .env raadihotels
```

Database and Redis should be provided via env or linked containers.
