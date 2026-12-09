"""The suite's settings with django-mcpz and this package's app taken out.

Only what names them is removed: the three apps and the routes that reach
django-mcpz. Everything else is the suite's, so a difference in behaviour is
down to the packages being absent.
"""

from tests.settings import *  # noqa: F403

INSTALLED_APPS = [
    app
    for app in INSTALLED_APPS  # noqa: F405
    if app
    not in {
        "django_mcpz",
        "django_mcpz.oauth",
        "mvp_accounts.integrations.mcp",
    }
]

ROOT_URLCONF = "tests.urls_without_mcp"
