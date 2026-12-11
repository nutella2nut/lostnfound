import os
from pathlib import Path
import importlib.util
from urllib.parse import urlparse
import dj_database_url
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
# Load settings from a .env file next to manage.py, if present (used on GoDaddy).
# Variables already set in the environment take priority.
load_dotenv(BASE_DIR / ".env")
HAS_WHITENOISE = importlib.util.find_spec("whitenoise") is not None

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if os.environ.get("DJANGO_DEBUG", "1") == "1":
        SECRET_KEY = "dev-secret-key-DO-NOT-USE-IN-PRODUCTION"
    else:
        raise RuntimeError("DJANGO_SECRET_KEY must be set in production.")

DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

# ALLOWED_HOSTS configuration
# Default hosts for local development
allowed_hosts_list = ["localhost", "127.0.0.1"]

# Add Railway domain if running on Railway
if os.environ.get("RAILWAY_ENVIRONMENT") or os.environ.get("RAILWAY_PUBLIC_DOMAIN"):
    # Railway uses *.up.railway.app domains
    # Add common Railway domain patterns
    allowed_hosts_list.append("lostnfound-production.up.railway.app")
    # Also allow any Railway domain via environment variable
    railway_domain = os.environ.get("RAILWAY_PUBLIC_DOMAIN")
    if railway_domain and railway_domain not in allowed_hosts_list:
        allowed_hosts_list.append(railway_domain)

# Vercel exposes both the deployment-specific hostname and the stable production
# hostname without a URL scheme. Trust those exact hosts instead of using a
# wildcard for every vercel.app deployment.
vercel_domains = {
    os.environ.get("VERCEL_URL", "").strip(),
    os.environ.get("VERCEL_PROJECT_PRODUCTION_URL", "").strip(),
}
for domain in vercel_domains:
    if domain and domain not in allowed_hosts_list:
        allowed_hosts_list.append(domain)

# Allow additional hosts via DJANGO_ALLOWED_HOSTS environment variable
env_hosts = os.environ.get("DJANGO_ALLOWED_HOSTS", "")
if env_hosts:
    for host in env_hosts.split(","):
        host = host.strip()
        if host and host not in allowed_hosts_list:
            allowed_hosts_list.append(host)

ALLOWED_HOSTS: list[str] = allowed_hosts_list

# CSRF_TRUSTED_ORIGINS configuration
# Default origins for local development
csrf_trusted_origins_list = ["http://localhost:8000", "http://127.0.0.1:8000"]

# Check if we're on Railway (multiple indicators)
is_railway = (
    os.environ.get("RAILWAY_ENVIRONMENT") or
    os.environ.get("RAILWAY_PUBLIC_DOMAIN")
)

if is_railway:
    # Trust the proxy's forwarded scheme so request.is_secure() is correct.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

    # Always add the specific production domain
    railway_prod_domain = "https://lostnfound-production.up.railway.app"
    if railway_prod_domain not in csrf_trusted_origins_list:
        csrf_trusted_origins_list.append(railway_prod_domain)
    
    # Also allow any Railway domain via environment variable
    railway_domain = os.environ.get("RAILWAY_PUBLIC_DOMAIN")
    if railway_domain:
        # Remove any trailing slashes and ensure it starts with https://
        railway_domain = railway_domain.strip().rstrip("/")
        railway_origin = railway_domain if railway_domain.startswith("http") else f"https://{railway_domain}"
        # Remove trailing slash if present
        railway_origin = railway_origin.rstrip("/")
        if railway_origin not in csrf_trusted_origins_list:
            csrf_trusted_origins_list.append(railway_origin)
    
    # Also check RAILWAY_STATIC_URL which might contain the domain
    railway_static = os.environ.get("RAILWAY_STATIC_URL", "")
    if railway_static:
        # Extract domain from static URL if it's a full URL
        if railway_static.startswith("http"):
            parsed = urlparse(railway_static)
            railway_origin = f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
            if railway_origin not in csrf_trusted_origins_list:
                csrf_trusted_origins_list.append(railway_origin)

# Add exact Vercel deployment origins.
for domain in vercel_domains:
    if domain:
        vercel_origin = f"https://{domain}"
        if vercel_origin not in csrf_trusted_origins_list:
            csrf_trusted_origins_list.append(vercel_origin)

if os.environ.get("VERCEL") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Allow additional origins via DJANGO_CSRF_TRUSTED_ORIGINS.
env_origins = os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "")
if env_origins:
    for origin in env_origins.split(","):
        origin = origin.strip().rstrip("/")
        if origin:
            # Ensure it has a protocol
            if not origin.startswith("http"):
                origin = f"https://{origin}"
            if origin not in csrf_trusted_origins_list:
                csrf_trusted_origins_list.append(origin)

CSRF_TRUSTED_ORIGINS: list[str] = csrf_trusted_origins_list

# Authentication cookies are only sent over HTTPS in deployed environments.
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "inventory",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
]

if HAS_WHITENOISE:
    MIDDLEWARE.append("whitenoise.middleware.WhiteNoiseMiddleware")

MIDDLEWARE += [
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "inventory.middleware.AuditLogMiddleware",
]

ROOT_URLCONF = "lost_and_found_project.urls"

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
                "inventory.context_processors.user_permissions",
                "inventory.context_processors.site_settings",
            ],
        },
    },
]

WSGI_APPLICATION = "lost_and_found_project.wsgi.application"

# Database configuration
# Use MySQL in production (DATABASE_URL=mysql://user:pass@host:3306/dbname),
# otherwise fall back to SQLite for local development
database_url = os.environ.get("DATABASE_URL")
if database_url:
    # PyMySQL is pure Python (no compiler needed on shared hosting); register it
    # under the MySQLdb name that Django's MySQL backend imports.
    import pymysql

    pymysql.install_as_MySQLdb()
    DATABASES = {
        "default": dj_database_url.parse(
            database_url,
            conn_max_age=0 if os.environ.get("VERCEL") == "1" else 600,
        )
    }
    DATABASES["default"].setdefault("OPTIONS", {}).update({
        "charset": "utf8mb4",
        "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
    })
    # Optional CA certificate for hosts that require TLS connections.
    db_ssl_ca = os.environ.get("DB_SSL_CA")
    if db_ssl_ca:
        DATABASES["default"]["OPTIONS"]["ssl"] = {"ca": db_ssl_ca}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"


if HAS_WHITENOISE:
    STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

# Media storage (§5)
MEDIA_BACKEND = os.environ.get("MEDIA_BACKEND", "local").lower()

if MEDIA_BACKEND == "s3":
    DEFAULT_FILE_STORAGE = "storages.backends.s3boto3.S3Boto3Storage"
    AWS_ACCESS_KEY_ID = os.environ["AWS_ACCESS_KEY_ID"]
    AWS_SECRET_ACCESS_KEY = os.environ["AWS_SECRET_ACCESS_KEY"]
    AWS_STORAGE_BUCKET_NAME = os.environ["AWS_STORAGE_BUCKET_NAME"]
    AWS_S3_ENDPOINT_URL = os.environ.get("AWS_S3_ENDPOINT_URL")
    AWS_S3_REGION_NAME = os.environ.get("AWS_S3_REGION_NAME", "auto")
    AWS_S3_CUSTOM_DOMAIN = os.environ.get("AWS_S3_CUSTOM_DOMAIN")
    AWS_S3_ADDRESSING_STYLE = "virtual"
    AWS_S3_SIGNATURE_VERSION = "s3v4"
    AWS_DEFAULT_ACL = None
    AWS_S3_OBJECT_PARAMETERS = {"CacheControl": "public, max-age=31536000, immutable"}
    AWS_QUERYSTRING_AUTH = False
else:
    MEDIA_URL = "/media/"
    MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

#
# Microsoft 365 OAuth2 configuration (§1.9)
#
MS_OAUTH_TENANT_ID = os.environ.get("MS_OAUTH_TENANT_ID", "")
MS_OAUTH_CLIENT_ID = os.environ.get("MS_OAUTH_CLIENT_ID", "")
MS_OAUTH_CLIENT_SECRET = os.environ.get("MS_OAUTH_CLIENT_SECRET", "")
MS_OAUTH_SCOPES = os.environ.get(
    "MS_OAUTH_SCOPES",
    "https://outlook.office.com/IMAP.AccessAsUser.All https://outlook.office.com/SMTP.Send offline_access",
)
MS_OAUTH_REDIRECT_URI = os.environ.get("MS_OAUTH_REDIRECT_URI", "http://localhost:8765/oauth/callback")
MS_OAUTH_AUTHORITY = os.environ.get(
    "MS_OAUTH_AUTHORITY",
    f"https://login.microsoftonline.com/{MS_OAUTH_TENANT_ID}" if MS_OAUTH_TENANT_ID else "https://login.microsoftonline.com/common",
)
MS_OAUTH_TOKEN_ENCRYPTION_KEY = os.environ.get("MS_OAUTH_TOKEN_ENCRYPTION_KEY", "")

#
# Outgoing email configuration (SMTP)
# Uses OAuth2 XOAUTH2 when MS_OAUTH_CLIENT_ID is set, falls back to basic auth otherwise.
# Set EMAIL_BACKEND env var to override auto-detection.
#
_email_backend_override = os.environ.get("EMAIL_BACKEND", "")
if _email_backend_override:
    # Explicit override — used for local testing with Django's filebased or
    # console backend so no real SMTP/OAuth credentials are needed. The dummy
    # EMAIL_HOST/EMAIL_HOST_USER defaults keep send_system_email() from silently
    # skipping (it no-ops when those are empty).
    EMAIL_BACKEND = _email_backend_override
    EMAIL_HOST = os.environ.get("EMAIL_HOST", "localhost")
    EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "25"))
    EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", os.environ.get("LF_EMAIL_ADDRESS", ""))
    EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
    EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "0") == "1"
    EMAIL_USE_SSL = os.environ.get("EMAIL_USE_SSL", "0") == "1"
    if os.environ.get("EMAIL_FILE_PATH"):
        EMAIL_FILE_PATH = os.environ.get("EMAIL_FILE_PATH")
elif MS_OAUTH_CLIENT_ID:
    EMAIL_BACKEND = "inventory.email_backends.MicrosoftOAuth2EmailBackend"
    EMAIL_HOST = os.environ.get("EMAIL_HOST", "smtp-mail.outlook.com")
    EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
    EMAIL_USE_TLS = True
    EMAIL_USE_SSL = False
    EMAIL_HOST_USER = os.environ.get("LF_EMAIL_ADDRESS", "")
    EMAIL_HOST_PASSWORD = ""  # Unused with XOAUTH2
elif os.environ.get("EMAIL_HOST"):
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = os.environ.get("EMAIL_HOST")
    EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
    EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
    EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") == "1"
elif DEBUG and os.environ.get("VERCEL") != "1":
    # Local development: print outgoing email to the runserver console.
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    EMAIL_HOST = "localhost"
    EMAIL_HOST_USER = os.environ.get("LF_EMAIL_ADDRESS", "")
else:
    raise RuntimeError(
        "Email is not configured. Set EMAIL_HOST (for SMTP) or MS_OAUTH_CLIENT_ID (for OAuth2). "
        "The console email backend has been removed to prevent silent failures."
    )

# The lost & found mailbox (From address, IMAP inbox) is set in Settings → General
# & branding. LF_EMAIL_ADDRESS below only seeds it on a fresh database.
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", os.environ.get("LF_EMAIL_ADDRESS", "webmaster@localhost"))

#
# Incoming email (IMAP) configuration for student submissions
# These are used by the check_emails management command.
#
LF_EMAIL_ADDRESS = os.environ.get("LF_EMAIL_ADDRESS", "")
LF_EMAIL_PASSWORD = os.environ.get("LF_EMAIL_PASSWORD", "")
LF_IMAP_HOST = os.environ.get("LF_IMAP_HOST", "outlook.office365.com")
LF_IMAP_PORT = int(os.environ.get("LF_IMAP_PORT", "993"))
LF_IMAP_MAILBOX = os.environ.get("LF_IMAP_MAILBOX", "INBOX")
LF_ALLOWED_SENDER_DOMAIN = os.environ.get("LF_ALLOWED_SENDER_DOMAIN", "@tisb.ac.in")
LF_EMAIL_DISPLAY_NAME = os.environ.get("LF_EMAIL_DISPLAY_NAME", "TRACE Lost & Found")

# Shared secret for /internal/check-emails/, called on a schedule by GitHub Actions.
CRON_SECRET = os.environ.get("CRON_SECRET", "")

# Broadcast recipients (§2.2)
_broadcast_raw = os.environ.get("LF_BROADCAST_RECIPIENTS", "raadvait@tisb.ac.in,nsiddharth@tisb.ac.in")
LF_BROADCAST_RECIPIENTS_LIST = list(dict.fromkeys(
    addr.strip().lower() for addr in _broadcast_raw.split(",") if addr.strip()
))

# Public base URL used to build absolute links in outbound staff emails.
MAGIC_LINK_BASE_URL = os.environ.get("MAGIC_LINK_BASE_URL", "")

# Google Gemini API Key (currently in use for AI features)
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")

# Authentication
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "inventory:item_list"
LOGOUT_REDIRECT_URL = "inventory:item_list"

# Logging: send inventory (e.g. email) errors to stdout so they appear in Railway logs
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simple": {
            "format": "{levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "simple",
        },
    },
    "loggers": {
        "inventory": {
            "handlers": ["console"],
            "level": "INFO",
        },
    },
}

from django.contrib.auth import get_user_model

if os.environ.get("CREATE_SUPERUSER") == "true":
    User = get_user_model()
    username = os.environ.get("DJANGO_SUPERUSER_USERNAME")
    email = os.environ.get("DJANGO_SUPERUSER_EMAIL")
    password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")

    if username and password:
        if not User.objects.filter(username=username).exists():
            User.objects.create_superuser(username=username, email=email, password=password)
            print("Superuser created.")


