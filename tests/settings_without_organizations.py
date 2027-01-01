"""The suite's settings with django-organizations taken out.

Only what names it is removed: its app and the routes that reach it. Everything
else is the suite's, so a difference in behaviour is down to the package being
absent.
"""

from tests.settings import *  # noqa: F403

INSTALLED_APPS = [
    app
    for app in INSTALLED_APPS  # noqa: F405
    if app != "organizations"
]

ROOT_URLCONF = "tests.urls_without_organizations"
