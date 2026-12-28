"""Réglages Django d'Omni. Même code pour Community (mono-organisation) et Cloud (multi-tenant)."""
import json
import os
from pathlib import Path

from omni.registry import Graph, discover

BASE_DIR = Path(__file__).resolve().parent.parent

# Local settings file (not versioned): KEY=VALUE lines, without overriding the real environment.
_ENV_FILE = BASE_DIR / ".env"
if _ENV_FILE.exists():
    for _line in _ENV_FILE.read_text(encoding="utf-8").splitlines():
        if _line.strip() and not _line.lstrip().startswith("#") and "=" in _line:
            _key, _value = _line.split("=", 1)
            os.environ.setdefault(_key.strip(), _value.strip())
SECRET_KEY = os.environ.get("OMNI_SECRET_KEY", "dev-only-change-me")
DEBUG = os.environ.get("OMNI_DEBUG", "1") == "1"
ALLOWED_HOSTS = os.environ.get("OMNI_ALLOWED_HOSTS", "*").split(",")
OMNI_EDITION = os.environ.get("OMNI_EDITION", "community")      # community | cloud
OMNI_MULTI_TENANT = OMNI_EDITION == "cloud"
OMNI_TELEMETRY = os.environ.get("OMNI_TELEMETRY", "0") == "1"   # désactivée par défaut

# Modules chargés dans l'ordre du graphe de dépendances, comme le chargeur d' .
_GRAPH = Graph(discover(BASE_DIR / "modules", BASE_DIR / "addons", BASE_DIR / "country_packs"))
OMNI_GRAPH = _GRAPH
_ENABLED = [m for m in os.environ.get("OMNI_ENABLED_MODULES", "").split(",") if m]
if _ENABLED:
    _wanted = {d for m in _ENABLED for d in _GRAPH.closure(m)}
    OMNI_MODULES = [n for n in _GRAPH.load_order() if n in _wanted or _GRAPH.manifests[n].is_core]
else:
    OMNI_MODULES = _GRAPH.load_order()

INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework.authtoken",
    "drf_spectacular",
    "omni.core",
    # Modules, add-ons et packs pays : apps Django chargées dans l'ordre du graphe.
    # OMNI_ENABLED_MODULES limite le chargement (ex. "sales,correspondence") ;
    # leurs dépendances sont ajoutées automatiquement. Vide = tout le catalogue.
    *[Path(str(_GRAPH.manifests[n].path)).parent.relative_to(BASE_DIR).as_posix().replace("/", ".")
      for n in OMNI_MODULES],
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "omni.core.middleware.CurrentEntityMiddleware",
    "omni.core.rls.RowLevelSecurityMiddleware",       # PostgreSQL RLS (OMNI_RLS=1)
]
ROOT_URLCONF = "omni.urls"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [],
              "APP_DIRS": True, "OPTIONS": {"context_processors": [
                  "django.template.context_processors.request",
                  "django.contrib.auth.context_processors.auth",
                  "django.contrib.messages.context_processors.messages"]}}]

if os.environ.get("DATABASE_HOST"):
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": os.environ["DATABASE_HOST"], "NAME": os.environ.get("DATABASE_NAME", "omni"),
        "USER": os.environ.get("DATABASE_USER", "omni"), "PASSWORD": os.environ.get("DATABASE_PASSWORD", ""),
    }}
else:
    # timeout: wait up to 20 s for a lock held by another process (tests, scripts) instead of failing at once
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(BASE_DIR / "omni.sqlite3"),
                             "OPTIONS": {"timeout": 20}}}

# One PostgreSQL schema per application (omni.core.schemas): on by default with PostgreSQL. Each application's
# tables go to `app_<code>` unless OMNI_DB_SCHEMAS names another schema, e.g. '{"payroll": "rh_paie"}'.
# The core (entities, users, rights) stays in `public`. Without PostgreSQL this has no effect.
OMNI_DB_SCHEMAS_ENABLED = os.environ.get("OMNI_DB_SCHEMAS_ENABLED", "1") == "1"
OMNI_DB_SCHEMAS = json.loads(os.environ.get("OMNI_DB_SCHEMAS", "{}") or "{}")

LANGUAGE_CODE = "fr"
LANGUAGES = [("fr", "Français"), ("en", "English")]
LOCALE_PATHS = [BASE_DIR / "locale"]
USE_I18N = True
USE_TZ = True
TIME_ZONE = "Africa/Douala"
STATIC_URL = "static/"
# Uploaded files (archives). Served only through the API, which checks rights and logs access.
MEDIA_ROOT = Path(os.environ.get("OMNI_MEDIA_ROOT", BASE_DIR / "media"))
OMNI_MAX_UPLOAD_MB = int(os.environ.get("OMNI_MAX_UPLOAD_MB", "20"))
DATA_UPLOAD_MAX_MEMORY_SIZE = 25 * 1024 * 1024
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated",
                                   "omni.core.two_factor.SetupRequiredPermission"],
    "DEFAULT_PAGINATION_CLASS": "omni.core.pagination.OmniPagination",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "omni.core.errors.exception_handler",
    "UNAUTHENTICATED_USER": "django.contrib.auth.models.AnonymousUser",
}
SPECTACULAR_SETTINGS = {
    "TITLE": "Omni API",
    "VERSION": "1",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
}
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "loggers": {"omni": {"handlers": ["console"], "level": os.environ.get("OMNI_LOG_LEVEL", "INFO")}},
}

# Module 5 Notifications: SMTP when EMAIL_HOST is set, console otherwise (development).
EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") == "1"
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "omni@localhost")
EMAIL_BACKEND = ("django.core.mail.backends.smtp.EmailBackend" if EMAIL_HOST
                 else "django.core.mail.backends.console.EmailBackend")
OMNI_FRONTEND_URL = os.environ.get("OMNI_FRONTEND_URL", "http://localhost:3000")

# Production: Redis for the shared cache (2FA lock, activation, settings) and the Celery broker.
REDIS_URL = os.environ.get("REDIS_URL", "")
if REDIS_URL:
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.redis.RedisCache", "LOCATION": REDIS_URL,
                          "KEY_PREFIX": "omni"}}
CELERY_BROKER_URL = REDIS_URL or "memory://"
CELERY_TASK_ALWAYS_EAGER = not REDIS_URL          # no broker: tasks run inline
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_SERIALIZER = CELERY_RESULT_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_IGNORE_RESULT = True

# PostgreSQL Row-Level Security (python manage.py omni_rls enable, then OMNI_RLS=1).
OMNI_RLS = os.environ.get("OMNI_RLS", "0") == "1"

# Edition Cloud: a suspended organisation is read only (module 124).
if "cloud_billing" in OMNI_MODULES:
    REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"] = [*REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"],
                                                 "modules.cloud_billing.permissions.ReadOnlyWhenSuspended"]
OMNI_PUBLIC_API_URL = os.environ.get("OMNI_PUBLIC_API_URL", "http://127.0.0.1:8000/api/v1")
