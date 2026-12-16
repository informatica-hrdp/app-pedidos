"""Configuración de Django para el proyecto de Pedidos."""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "dev-inseguro-cambiar-en-produccion")
DEBUG = os.getenv("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "comun",
    "cuentas",
    "catalogo",
    "pedidos",
    "reportes",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "cuentas.middleware.SesionAbsolutaMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# En producción los archivos estáticos los sirve WhiteNoise; en desarrollo los
# sirve `runserver`.
if not DEBUG:
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "comun.context_processors.roles",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# En el contenedor se usa MariaDB. Las variables llevan prefijo propio para no
# reutilizar por accidente las credenciales de la aplicación heredada (.env).
if os.getenv("PEDIDOS_DB_ENGINE", "sqlite") == "mysql":
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.getenv("PEDIDOS_DB_NAME", "pedidos"),
        "USER": os.getenv("PEDIDOS_DB_USER", "pedidos"),
        "PASSWORD": os.getenv("PEDIDOS_DB_PASSWORD", ""),
        "HOST": os.getenv("PEDIDOS_DB_HOST", "127.0.0.1"),
        "PORT": os.getenv("PEDIDOS_DB_PORT", "3306"),
        "OPTIONS": {"charset": "utf8mb4"},
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-ar"
TIME_ZONE = "America/Argentina/Buenos_Aires"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

AUTH_USER_MODEL = "cuentas.Usuario"

LOGIN_URL = "/login"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/login"

# Seguridad de sesión y cabeceras
SESSION_COOKIE_AGE = 8 * 60 * 60
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# La red interna puede funcionar por HTTP. Con PEDIDOS_HTTPS=1 se activan
# redirección, cookies seguras y HSTS para cuando haya TLS (por ejemplo Dokploy).
HTTPS = os.getenv("PEDIDOS_HTTPS", "0") == "1"
# Detrás del proxy interno de Dokploy, confiar en X-Forwarded-For para auditar
# la IP de origen. No activar si el servicio web queda accesible directo.
CONFIAR_PROXY = os.getenv("PEDIDOS_CONFIAR_PROXY", "0") == "1"
PEDIDOS_CONFIAR_PROXY = CONFIAR_PROXY
SECURE_SSL_REDIRECT = HTTPS
SESSION_COOKIE_SECURE = HTTPS
CSRF_COOKIE_SECURE = HTTPS
SECURE_HSTS_SECONDS = 31536000 if HTTPS else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = HTTPS
SECURE_HSTS_PRELOAD = HTTPS
if HTTPS:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

CSRF_TRUSTED_ORIGINS = [
    origen.strip()
    for origen in os.getenv("PEDIDOS_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origen.strip()
]

# Correo para recuperación de clave. En desarrollo usa consola; en producción
# se configura SMTP por variables de entorno (las credenciales van como secretos).
# El remitente real llega por entorno: el default es solo un marcador visible.
PASSWORD_RESET_TIMEOUT = 3600
EMAIL_BACKEND = os.getenv(
    "EMAIL_BACKEND",
    "django.core.mail.backends.console.EmailBackend"
    if DEBUG
    else "django.core.mail.backends.smtp.EmailBackend",
)
EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "<REMITENTE_CONFIGURADO>")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "1") == "1"
EMAIL_USE_SSL = os.getenv("EMAIL_USE_SSL", "0") == "1"
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "<REMITENTE_CONFIGURADO>")

# Los errores se registran en la salida del contenedor. El filtro quita la
# query string y las trazas, que pueden contener valores de formularios o
# búsquedas; nunca se registran usuarios, nombres, claves ni datos de personas.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "sin_datos_personales": {
            "()": "comun.logging.SinDatosPersonalesFilter",
        },
    },
    "formatters": {
        "seguro": {
            "format": "{asctime} {levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "consola": {
            "class": "logging.StreamHandler",
            "formatter": "seguro",
            "filters": ["sin_datos_personales"],
        },
    },
    "root": {
        "handlers": ["consola"],
        "level": "WARNING",
    },
    "loggers": {
        "django.request": {
            "handlers": ["consola"],
            "level": "ERROR",
            "propagate": False,
        },
        "django.security": {
            "handlers": ["consola"],
            "level": "WARNING",
            "propagate": False,
        },
        "catalogo": {
            "handlers": ["consola"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

if not DEBUG and SECRET_KEY.startswith("dev-"):
    raise ImproperlyConfigured(
        "Definí DJANGO_SECRET_KEY con un valor propio antes de ejecutar sin DEBUG."
    )

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
