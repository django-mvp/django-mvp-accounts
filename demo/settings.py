"""Settings for the demo project.

A demonstration target, never deployed. It runs on the development server so
this package can be looked at in a browser while it is being built, and it is
the one description of the application shell — `tests/settings.py` inherits
from this file rather than restating it.
"""

from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "django-insecure-demo-project-only"

DEBUG = True

# The development server is reached over the network by hostname, not only at
# localhost. DEBUG auto-allows localhost and nothing else, so a bare list here
# answers any other hostname with 400 Bad Request.
ALLOWED_HOSTS = ["*"]

# The development server speaks plain HTTP. A cookie marked Secure is discarded
# by the browser, which leaves GET pages rendering perfectly while every form
# post comes back 403.
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# First, so demo/templates/base.html wins over any library template of that
# name. A file there named after one django-mvp ships silently replaces it on
# every page.
INSTALLED_APPS = [
    "demo",
    # Ahead of allauth so its layouts and elements win, and ahead of mvp so its
    # Account Center overview is the one Django finds first.
    "mvp_accounts",
    # The consent page and the AI assistant pages. Ahead of django_mcpz.oauth,
    # so its consent and error templates are the ones Django finds.
    "mvp_accounts.integrations.mcp",
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.mfa",
    # Records where each account is signed in, which is what allauth's
    # sessions page lists.
    "allauth.usersessions",
    # allauth's test provider: it completes a sign-in on this machine, so every
    # social account page can be reached without credentials from a real one.
    "allauth.socialaccount.providers.dummy",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.sites",
    "django.contrib.staticfiles",
    # allauth's sessions page and security-key list load their date filters
    # from here, and fail to render without it.
    "django.contrib.humanize",
    # The API the demo's tokens reach, and the package that keeps the tokens.
    "rest_framework",
    "knox",
    # Keeps the organisations, their members and invitations that the
    # organisation pages show.
    "organizations",
    # Stores each person's preferences, which django-mvp's preferences page edits.
    "object_preferences",
    # The demo's MCP server, and its OAuth authorization server.
    "django_mcpz",
    "django_mcpz.oauth",
    "mvp",
    "daisy_cotton",
    # Stacks the header, body and footer of django-mvp's cards and dialogs.
    "mvp_layout",
    # The sign-in page layout demo/templates/mvp_accounts/entrance/base.html uses.
    # After mvp, so the shell's own components of the same name are the ones found.
    "daisy_cotton_ext",
    "easy_icons",
    "crispy_forms",
    "mvp_forms",
    "flex_menu",
    # django-mvp draws every list page's search, sort and filters from a
    # django-filter filterset and needs it installed.
    "django_filters",
    "django_cotton",
    # Reloads the browser on a change to a template, a stylesheet or Python. It
    # arrives with the shared development bundle rather than a pin of its own,
    # and its middleware removes itself from the chain unless DEBUG is on.
    "django_browser_reload",
]

SITE_ID = 1

# django-mvp keeps each person's preferences on the user model, which Django's own
# auth.User cannot carry.
AUTH_USER_MODEL = "demo.User"

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    # The shell puts the site's name in every page title, reading it from
    # request.site. This middleware is what puts it there.
    "django.contrib.sites.middleware.CurrentSiteMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # Applies the signed-in person's timezone and language to the request.
    "mvp.middleware.PreferencesMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    # With activity tracking on, keeps each recorded session's address,
    # browser and last-seen time current on every request.
    "allauth.usersessions.middleware.UserSessionsMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Last, because it rewrites the response body to insert its script tag and
    # anything that encodes or compresses the body has to run after it.
    "django_browser_reload.middleware.BrowserReloadMiddleware",
]

ROOT_URLCONF = "demo.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "mvp.context_processors.mvp_config",
            ],
        },
    },
]

WSGI_APPLICATION = "demo.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "demo.sqlite3",
        # allauth's user sessions write on every request, so concurrent
        # requests need WAL and a write lock taken up front.
        "OPTIONS": {
            "init_command": "PRAGMA journal_mode=WAL;",
            "transaction_mode": "IMMEDIATE",
            "timeout": 20,
        },
    }
}

AUTH_PASSWORD_VALIDATORS: list[dict] = []

AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

# Codes and links are kept for the outbox page rather than sent anywhere.
EMAIL_BACKEND = "demo.mail.OutboxEmailBackend"

# What a typical project runs. The tests reach the other half of each choice
# by overriding the setting, and rebuild allauth's URLconf where needed.
ACCOUNT_ADAPTER = "demo.adapter.DemoAccountAdapter"
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*", "password2*", "phone"]
ACCOUNT_EMAIL_VERIFICATION = "optional"
ACCOUNT_LOGIN_BY_CODE_ENABLED = True
ACCOUNT_REAUTHENTICATION_REQUIRED = True

# Passkey sign-up stays off: allauth allows it only with mandatory email
# verification by code. Security keys and passkeys need HTTPS or `localhost`.
# The fixed code is accepted only with DEBUG on, and the demo is never deployed.
MFA_SUPPORTED_TYPES = ["totp", "recovery_codes", "webauthn"]
MFA_PASSKEY_LOGIN_ENABLED = True
MFA_TRUST_ENABLED = True
MFA_TOTP_INSECURE_BYPASS_CODE = "123456"

# Only staff may hold API tokens here, so the demo shows a site that limits them.
# Left unset, every signed-in person may.
MVP_ACCOUNTS_API_TOKEN_ACCESS = "demo.access.staff_only"

# People at the students' domain may not create organisations here, so the demo
# shows a site that limits it. Left unset, every signed-in person may.
MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS = "demo.access.not_a_student"

# The sessions page can show when each session was last used. The demo turns
# it on so that column can be seen; the package leaves it to the project.
USERSESSIONS_TRACK_ACTIVITY = True

# A token is what the demo's API accepts. A person chooses how long a token
# made on the tokens page lasts, so the lifetime here only reaches tokens made
# by knox's own sign-in view. A person may hold five.
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["knox.auth.TokenAuthentication"],
}
REST_KNOX = {
    "TOKEN_TTL": timedelta(days=30),
    "TOKEN_LIMIT_PER_USER": 5,
}

LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"

CRISPY_ALLOWED_TEMPLATE_PACKS = ["daisyui"]
CRISPY_TEMPLATE_PACK = "daisyui"

FLEX_MENUS = {
    "renderers": {
        "sidebar": "mvp.renderers.SidebarRenderer",
    },
    "log_url_failures": DEBUG,
}

# Icons are referenced by name. django-mvp's pack covers the names the shell
# uses for itself; anything this project names goes on top of it. An
# unregistered name raises rather than drawing nothing.
EASY_ICONS = {
    "default": {
        "renderer": "easy_icons.renderers.ProviderRenderer",
        "config": {"tag": "i"},
        "packs": ["mvp.utils.BS5_ICONS"],
        "icons": {
            "overview": "bi bi-house",
            # A provider button draws the icon named after its provider id. The
            # package ships none: the project supplies one per provider it lists.
            "dummy": "bi bi-person-badge",
            # Names the AI assistant pages draw; a project maps them to its pack.
            "assistant": "bi bi-stars",
            "plug": "bi bi-plug",
            "tools": "bi bi-tools",
            "published": "bi bi-patch-check",
            "local-agent": "bi bi-terminal",
            "disconnect": "bi bi-plug",
        },
    },
}

# Deep-merged over django-mvp's defaults, so only the differences appear here.
MVP_CONFIG = {
    "layout": {
        "sidebar": {
            "title": "django-mvp-accounts",
        },
        # The switcher for the navigation bar, wrapped to hide it on a phone.
        # The account menu carries the same rows through the sidebar footer
        # this project overrides.
        "navbar": {"end": ["demo.organization_switcher"]},
    },
    "theme": {
        # Several to switch between, so what this package renders can be looked
        # at light and dark without editing a setting.
        "choices": ["light", "dark", "corporate", "dracula"],
    },
}

STATIC_URL = "/static/"

USE_TZ = True
USE_I18N = True
LANGUAGE_CODE = "en-us"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
