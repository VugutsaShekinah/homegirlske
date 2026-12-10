"""
Django settings for the HomeGirls KE website.

HOW CONFIGURATION WORKS
-----------------------
Anything that differs between your laptop and the live server (secret key,
database, debug flag, allowed hostnames) is NOT written here. It is read from
environment variables, which locally come from the `.env` file in the project
root and on Render come from the service's Environment tab.

`.env` is git-ignored. `.env.example` lists every variable with a safe dummy
value so the next maintainer knows what to set.

Reference: https://docs.djangoproject.com/en/5.2/ref/settings/
"""

import sys
from pathlib import Path

import environ

# BASE_DIR is the project root (the folder containing manage.py).
BASE_DIR = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Environment variables
# ---------------------------------------------------------------------------
env = environ.Env(
    # (type, default). Defaults apply only when the variable is absent.
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, []),
    CSRF_TRUSTED_ORIGINS=(list, []),
)
# Load .env if it exists. On Render there is no .env; variables come from the
# dashboard instead, so this line silently does nothing there.
environ.Env.read_env(BASE_DIR / ".env")

# ---------------------------------------------------------------------------
# Core security settings
# ---------------------------------------------------------------------------
# No default on purpose: the site must refuse to start without a real key.
SECRET_KEY = env("SECRET_KEY")

# DEBUG shows detailed error pages. Never True in production: it leaks settings.
DEBUG = env("DEBUG")

# Hostnames this site may be served from, e.g. "localhost,127.0.0.1,homegirls.onrender.com"
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

# Origins allowed to send POST forms, needed on Render (https://...onrender.com).
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")

# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic",  # let WhiteNoise serve static files even in dev
    "django.contrib.staticfiles",
    # HomeGirls KE apps
    "core",
    "initiatives",
    "volunteers",
    "donations",
    "events",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # must sit right after SecurityMiddleware
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Project-level templates folder, grouped by app inside it.
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.site_settings",  # `site` available in every template
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
# One variable, DATABASE_URL, describes the whole connection:
#   postgres://USER:PASSWORD@HOST:PORT/DBNAME
# Locally it points at your PostgreSQL 18; on Render it is injected automatically.
DATABASES = {
    "default": env.db("DATABASE_URL"),
}
# Keep connections open between requests (faster) and verify them first.
DATABASES["default"]["CONN_MAX_AGE"] = 60
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True

# ---------------------------------------------------------------------------
# Password validation for admin accounts
# ---------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# Internationalisation
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-gb"
TIME_ZONE = "Africa/Nairobi"  # event times are entered and shown in Kenyan time
USE_I18N = True
USE_THOUSAND_SEPARATOR = True  # KES 12,500 rather than 12500
USE_TZ = True  # stored in UTC in the database, converted on display

# ---------------------------------------------------------------------------
# Static files (CSS, JS, logo) and media files (admin uploads)
# ---------------------------------------------------------------------------
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]   # where WE put files
STATIC_ROOT = BASE_DIR / "staticfiles"     # where `collectstatic` gathers them for production

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"            # local uploads; swapped for cloud storage at deployment

# True while `manage.py test` runs; the test runner forces DEBUG=False so we
# can't rely on DEBUG alone to pick the simple storage below.
TESTING = len(sys.argv) > 1 and sys.argv[1] == "test"

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        # Production: compress files and add a content hash to each filename so
        # browsers never cache stale CSS/JS. Needs `collectstatic` to have run.
        # Development/tests: plain storage, no manifest required.
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG or TESTING
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        ),
    },
}
# If a file is missing from the manifest, serve the unhashed name instead of crashing.
WHITENOISE_MANIFEST_STRICT = False

# Optional: uploaded images in the cloud. Render's disk is wiped on each deploy,
# so production needs external media storage. Nothing here activates unless
# CLOUDINARY_URL is set AND `django-cloudinary-storage` is installed. Decision
# pending (see docs/DEPLOYMENT.md).
CLOUDINARY_URL = env("CLOUDINARY_URL", default="")
if CLOUDINARY_URL:
    INSTALLED_APPS += ["cloudinary_storage", "cloudinary"]
    STORAGES["default"] = {"BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage"}

# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------
# Console backend prints emails to the terminal. Swap via env var in production.
EMAIL_BACKEND = env("EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="HomeGirls KE <noreply@example.com>")
# Where admin notifications go (comma-separated list).
NOTIFICATION_EMAILS = env.list("NOTIFICATION_EMAILS", default=[])
# SMTP settings, only read when EMAIL_BACKEND is the SMTP backend.
EMAIL_HOST = env("EMAIL_HOST", default="")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)

# ---------------------------------------------------------------------------
# Production-only hardening (switched on when DEBUG is False)
# ---------------------------------------------------------------------------
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")  # Render terminates TLS for us
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

# ---------------------------------------------------------------------------
# Cache (used for SiteSettings and form rate limiting)
# ---------------------------------------------------------------------------
# Local-memory cache is per process; fine for one web worker. Swap for Redis
# via env if the site ever runs several workers and needs shared limits.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "homegirlske",
    }
}

# ---------------------------------------------------------------------------
# Public form protection
# ---------------------------------------------------------------------------
# Max submissions per client IP per form within the window (seconds).
FORM_RATE_LIMIT = env.int("FORM_RATE_LIMIT", default=10)
FORM_RATE_WINDOW = env.int("FORM_RATE_WINDOW", default=600)
# Submissions faster than this (seconds after the page loaded) are treated as bots.
FORM_MIN_SECONDS = env.int("FORM_MIN_SECONDS", default=3)

# Django messages -> Bootstrap alert classes
from django.contrib.messages import constants as message_constants  # noqa: E402
MESSAGE_TAGS = {message_constants.ERROR: "danger"}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
