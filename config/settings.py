"""
Django settings for the AI E-commerce Chatbot project.
"""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # python-dotenv not installed yet -- fall back to real environment variables.
    pass

BASE_DIR = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------------
# Core / Security
# --------------------------------------------------------------------------
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-change-this-key-in-production-1234567890",
)

DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"

ALLOWED_HOSTS = [host.strip() for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if host.strip()]

# Add Render domain support
render_host = os.environ.get("RENDER_EXTERNAL_URL")
if render_host:
    # Extract hostname from full URL (e.g., https://aichatbot-ygul.onrender.com -> aichatbot-ygul.onrender.com)
    render_hostname = render_host.replace("https://", "").replace("http://", "").strip("/")
    if render_hostname and render_hostname not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(render_hostname)
# Fallback: allow all .onrender.com domains in production (Render doesn't set RENDER_EXTERNAL_URL in render.yaml)
if not render_host and not DEBUG:
    ALLOWED_HOSTS.append("*.onrender.com")

# Add Vercel domain support
vercel_host = os.environ.get("VERCEL_URL")
if vercel_host and vercel_host not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(vercel_host)

CSRF_TRUSTED_ORIGINS = [
    "https://*.vercel.app",
    "https://*.vercel.app/",
    "https://*.onrender.com",
]
if render_host and render_host not in CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS.append(render_host)
if vercel_host:
    vercel_origin = f"https://{vercel_host}"
    if vercel_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(vercel_origin)

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# --------------------------------------------------------------------------
# Applications
# --------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    # Local apps
    "products.apps.ProductsConfig",
    "chat.apps.ChatConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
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
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# --------------------------------------------------------------------------
# Database
# --------------------------------------------------------------------------
# Database selection precedence:
# 1. DATABASE_URL environment variable (recommended) — supports postgres and sqlite schemes
# 2. DB_ENGINE / DB_NAME / DB_USER / DB_PASSWORD / DB_HOST / DB_PORT explicit env vars
# 3. Fallback to a local SQLite DB at BASE_DIR / "db.sqlite3"
from urllib.parse import urlparse

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
if DATABASE_URL:
    url = urlparse(DATABASE_URL)
    scheme = url.scheme or ""
    if scheme.startswith("postgres") or scheme in ("postgresql", "psql"):
        DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.postgresql",
                "NAME": url.path[1:] if url.path else "",
                "USER": url.username or "",
                "PASSWORD": url.password or "",
                "HOST": url.hostname or "",
                "PORT": url.port or "",
            }
        }
    elif scheme.startswith("sqlite"):
        # sqlite:///absolute/path/to/db.sqlite3  or sqlite:///:memory:
        if url.path and url.path != "/":
            db_path = Path(url.path)
        else:
            db_path = BASE_DIR / "db.sqlite3"
        DATABASES = {
            "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(db_path)}
        }
    else:
        # Unknown scheme — fall back to sqlite
        DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
else:
    # Check explicit DB_* env vars
    DB_ENGINE = os.environ.get("DB_ENGINE", "").strip()
    if DB_ENGINE:
        if DB_ENGINE in ("django.db.backends.postgresql", "postgres", "postgresql"):
            DATABASES = {
                "default": {
                    "ENGINE": "django.db.backends.postgresql",
                    "NAME": os.environ.get("DB_NAME", ""),
                    "USER": os.environ.get("DB_USER", ""),
                    "PASSWORD": os.environ.get("DB_PASSWORD", ""),
                    "HOST": os.environ.get("DB_HOST", ""),
                    "PORT": os.environ.get("DB_PORT", ""),
                }
            }
        else:
            # Allow other engines (e.g. sqlite) via DB_ENGINE
            DATABASES = {"default": {"ENGINE": DB_ENGINE, "NAME": os.environ.get("DB_NAME", BASE_DIR / "db.sqlite3")}}
    else:
        # Default: local sqlite
        DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": BASE_DIR / "db.sqlite3",
            }
        }

# --------------------------------------------------------------------------
# Password validation
# --------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --------------------------------------------------------------------------
# Internationalization
# --------------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# --------------------------------------------------------------------------
# Static & media files
# --------------------------------------------------------------------------
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Production security flags (set via environment in Render)
SECURE_SSL_REDIRECT = os.environ.get('SECURE_SSL_REDIRECT', 'True') == 'True'
SESSION_COOKIE_SECURE = os.environ.get('SESSION_COOKIE_SECURE', 'True') == 'True'
CSRF_COOKIE_SECURE = os.environ.get('CSRF_COOKIE_SECURE', 'True') == 'True'
SECURE_HSTS_SECONDS = int(os.environ.get('SECURE_HSTS_SECONDS', '2592000'))  # 30 days
SECURE_HSTS_INCLUDE_SUBDOMAINS = os.environ.get('SECURE_HSTS_INCLUDE_SUBDOMAINS', 'True') == 'True'
SECURE_HSTS_PRELOAD = os.environ.get('SECURE_HSTS_PRELOAD', 'False') == 'True'
# --------------------------------------------------------------------------
# Groq AI configuration
# --------------------------------------------------------------------------
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_TIMEOUT_SECONDS = int(os.environ.get("GROQ_TIMEOUT_SECONDS", "20"))

# Max number of products injected into a single AI prompt (keeps prompts small & fast)
MAX_PRODUCTS_IN_PROMPT = int(os.environ.get("MAX_PRODUCTS_IN_PROMPT", "8"))

# Max number of previous chat turns kept as conversational context
MAX_CHAT_HISTORY_TURNS = int(os.environ.get("MAX_CHAT_HISTORY_TURNS", "6"))

# --------------------------------------------------------------------------
# Logging
# --------------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {"class": "logging.StreamHandler"},
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "chat": {"handlers": ["console"], "level": "DEBUG" if DEBUG else "INFO", "propagate": False},
        "products": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}
