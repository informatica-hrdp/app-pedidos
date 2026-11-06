FROM python:3.14-slim

# Perfil de producción. Dokploy define DJANGO_SECRET_KEY, PEDIDOS_DB_PASSWORD,
# DJANGO_ALLOWED_HOSTS y, si publica con TLS, PEDIDOS_HTTPS=1.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=America/Argentina/Buenos_Aires \
    DJANGO_DEBUG=0 \
    DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1 \
    PEDIDOS_DB_ENGINE=mysql \
    PEDIDOS_DB_HOST=127.0.0.1 \
    PEDIDOS_DB_PORT=3306 \
    PEDIDOS_HTTPS=0

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        cron \
        mariadb-client \
        mariadb-server \
        tzdata \
    && ln -snf "/usr/share/zoneinfo/$TZ" /etc/localtime \
    && echo "$TZ" > /etc/timezone \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --create-home --shell /bin/sh pedidos

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Los estáticos se compilan con WhiteNoise en la imagen; no se necesita Node en
# producción. El usuario de la aplicación no corre como root.
RUN mkdir -p /var/lib/mysql /respaldos /run/mysqld \
    && DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput \
    && chmod +x /app/entrypoint.sh /app/scripts/respaldo.sh \
    && chown -R pedidos:pedidos /app /respaldos \
    && chown -R mysql:mysql /var/lib/mysql /run/mysqld

EXPOSE 8000
VOLUME ["/var/lib/mysql", "/respaldos"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
    CMD python -c "import urllib.request; req = urllib.request.Request('http://127.0.0.1:8000/login', headers={'X-Forwarded-Proto': 'https'}); urllib.request.urlopen(req, timeout=3)" || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "60", "--access-logfile", "-", "--error-logfile", "-"]
