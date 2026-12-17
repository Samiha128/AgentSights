"""
Settings (Phase 1: users + calls upload).

Princip: kol 7aja li katbdl bin dev w prod (secret, DB, limites) katji mn
environment variable. L-code ma kay3rfch fin kayn l-serveur.
(L-version l-kamla dyal l-ref mhfodha f settings_reference.py.txt)
"""
import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = os.getenv("DEBUG", "False").lower() in ("true", "1", "yes")

# Fail-fast: f prod ila SECRET_KEY nqsa, khass l-app twqf, machi tkhdm b key mchhoura.
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "dev-only-insecure-key"
    else:
        raise RuntimeError("SECRET_KEY is required when DEBUG is False")

ALLOWED_HOSTS = [h.strip() for h in os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "companies",
    "users",
    "calls",
    "reports",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "api.urls"
WSGI_APPLICATION = "api.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ── Database ─────────────────────────────────────────────────────────────
# Trade-off: SQLite f dev (zéro installation) vs PostgreSQL f prod (concurrence,
# JSONB, index). Ila DB_NAME mwjoud f .env -> PostgreSQL, sinon SQLite.
if os.getenv("DB_NAME"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME"),
            "USER": os.getenv("DB_USER"),
            "PASSWORD": os.getenv("DB_PASSWORD"),
            "HOST": os.getenv("DB_HOST", "localhost"),
            "PORT": os.getenv("DB_PORT", "5432"),
        }
    }
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}

AUTH_USER_MODEL = "users.MyUser"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ── Auth API ─────────────────────────────────────────────────────────────
# Phase 1: Session + Basic (sahl l-test b curl). Phase mn b3d: JWT f cookie HttpOnly.
REST_FRAMEWORK = {
    # JWT in httpOnly cookies only (see users/auth.py). No Basic auth: it would send the password on every request.
    "DEFAULT_AUTHENTICATION_CLASSES": ("users.auth.CookieJWTAuthentication",),
    "DEFAULT_THROTTLE_CLASSES": ("rest_framework.throttling.ScopedRateThrottle",),  # only views that set throttle_scope
    "DEFAULT_THROTTLE_RATES": {"login": os.getenv("LOGIN_THROTTLE_RATE", "10/min")},
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=int(os.getenv("ACCESS_TOKEN_MINUTES", "15"))),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=int(os.getenv("REFRESH_TOKEN_DAYS", "7"))),
    "AUTH_HEADER_TYPES": ("Bearer",),
}
# Cookies are only sent over HTTPS outside DEBUG. SameSite=Lax blocks cross-site POSTs (CSRF) while still allowing normal
# navigation. Frontend and API must share a site; if you deploy them on different sites you need SameSite=None + CSRF tokens.
AUTH_COOKIE_SECURE = not DEBUG
AUTH_COOKIE_SAMESITE = os.getenv("AUTH_COOKIE_SAMESITE", "Lax")

CORS_ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    if o.strip()
]
CORS_ALLOW_CREDENTIALS = True

# ── Upload ───────────────────────────────────────────────────────────────
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Limite applicative (validée f serializer) = source de vérité.
MAX_AUDIO_UPLOAD_BYTES = int(os.getenv("MAX_AUDIO_UPLOAD_MB", "100")) * 1024 * 1024
# Limite Django (couche HTTP) khass tkon >= l-limite applicative, sinon Django
# yrfd l-request 9bel ma twsl l-validation dyalna w l-message ykon mbham.
# Had l-limite kat3ni ghir les champs non-fichiers; les fichiers kayn-zlo l disque f
# tmp (FILE_UPLOAD_MAX_MEMORY_SIZE) bach ma yt7mlch f RAM.
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

# ── Queue (Celery + Redis) ───────────────────────────────────────────────
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
# النتائج تُخزَّن في قاعدة البيانات (Call.results) وليس في Redis: مصدر حقيقة واحد.
CELERY_TASK_IGNORE_RESULT = True
# acks_late: لا تُحذف الرسالة من الطابور إلا بعد انتهاء المهمة، فلا تضيع إذا مات العامل.
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
# prefetch=1: العامل لا يحجز مهامًا مسبقًا. المهام طويلة (دقائق) وحجز مهام يظلم باقي العمال.
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_SOFT_TIME_LIMIT = 25 * 60
CELERY_TASK_TIME_LIMIT = 30 * 60
# visibility_timeout يجب أن يكون أكبر من أطول مهمة، وإلا أعاد Redis تسليم مهمة ما زالت تعمل.
CELERY_BROKER_TRANSPORT_OPTIONS = {"visibility_timeout": 60 * 60}
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True

CELERY_BEAT_SCHEDULE = {
    "recover-stuck-calls": {"task": "calls.tasks.recover_stuck_calls", "schedule": 5 * 60},
    "requeue-pending-calls": {"task": "calls.tasks.requeue_pending_calls", "schedule": 5 * 60},
    "cleanup-orphan-files": {"task": "calls.tasks.cleanup_orphan_files", "schedule": 60 * 60},
}

# ── سياسة المعالجة (قرارات عمل قابلة للتعديل بلا تغيير الكود) ─────────────────
CALL_MAX_ATTEMPTS = int(os.getenv("CALL_MAX_ATTEMPTS", "3"))
# أكبر من CELERY_TASK_TIME_LIMIT، فلا نعدّ مهمة عالقة وهي ما زالت تعمل ضمن حدّها.
CALL_STUCK_AFTER_MINUTES = int(os.getenv("CALL_STUCK_AFTER_MINUTES", "35"))
# pending لم يُلمس منذ هذه المدة = على الأرجح لم يصل إلى الطابور (انقطاع بين الحفظ والإرسال).
CALL_REQUEUE_AFTER_MINUTES = int(os.getenv("CALL_REQUEUE_AFTER_MINUTES", "10"))
MAX_ACTIVE_CALLS_PER_AGENT = int(os.getenv("MAX_ACTIVE_CALLS_PER_AGENT", "20"))
MAX_CALL_DURATION_SEC = int(os.getenv("MAX_CALL_DURATION_SEC", str(3 * 60 * 60)))
ORPHAN_FILE_MIN_AGE_MINUTES = int(os.getenv("ORPHAN_FILE_MIN_AGE_MINUTES", "60"))
FFPROBE_BIN = os.getenv("FFPROBE_BIN", "ffprobe")
# "full" = النماذج الحقيقية (Whisper + pyannote + تحليل). "stub" = نتيجة وهمية سريعة للاختبارات/التطوير بلا نماذج.
ANALYSIS_BACKEND = os.getenv("ANALYSIS_BACKEND", "full")
# Public showcase without ML models: uploads are matched to precomputed analyses (see calls/demo.py).
DEMO_MODE = os.getenv("DEMO_MODE", "").lower() in ("1", "true", "yes")
FAKE_ANALYSIS_SECONDS = float(os.getenv("FAKE_ANALYSIS_SECONDS", "2"))  # للمسار الوهمي فقط
