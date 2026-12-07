"""Minimal Django settings for the test suite of wagtail-seo-tools."""

SECRET_KEY = "test-only-not-a-secret"

DEBUG = False

# The tests request several hostnames to check the multi-site behaviour.
ALLOWED_HOSTS = ["*"]

# An in-memory SQLite database is created fresh for every test run.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

INSTALLED_APPS = [
    "wagtail_seo_tools",
    "tests.testapp",
    "wagtail.contrib.forms",
    "wagtail.contrib.redirects",
    "wagtail.contrib.settings",
    "wagtail.embeds",
    "wagtail.sites",
    "wagtail.users",
    "wagtail.snippets",
    "wagtail.documents",
    "wagtail.images",
    "wagtail.search",
    "wagtail.admin",
    "wagtail",
    "modelcluster",
    "taggit",
    "django_filters",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.sitemaps",
    "django.contrib.staticfiles",
]

ROOT_URLCONF = "tests.urls"

# The compatibility test with wagtail-seo runs only when that package is installed.
try:
    import wagtailseo  # noqa: F401
except ImportError:
    pass
else:
    INSTALLED_APPS += ["wagtailseo", "tests.seo_compat"]

MIDDLEWARE = [
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "wagtail.contrib.settings.context_processors.settings",
            ],
        },
    },
]

STATIC_URL = "/static/"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

USE_TZ = True

WAGTAIL_SITE_NAME = "wagtail-seo-tools tests"
WAGTAILADMIN_BASE_URL = "http://localhost"
