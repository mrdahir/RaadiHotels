# RaadiHotels - production-grade Booking.com clone
# Python 3.12, Django 5.1.1
FROM python:3.12-slim as builder
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn gevent

FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY . .
ENV DJANGO_ENV=production
ENV PYTHONUNBUFFERED=1
RUN python manage.py collectstatic --noinput 2>/dev/null || true
EXPOSE 8000
# Gunicorn: 3 sync workers + gevent for async (adjust workers for 4CPU/8GB)
CMD ["gunicorn", "config.wsgi:application", "-b", "0.0.0.0:8000", "-w", "3", "-k", "gevent", "--timeout", "30", "--access-logfile", "-", "--error-logfile", "-"]
