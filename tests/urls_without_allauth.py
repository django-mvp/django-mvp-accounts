"""The demo's routes without allauth's, for a project that does not install it."""

from django.apps import apps
from django.urls import include, path

from demo.views import OverviewView

# Not ``demo.urls``, which routes allauth's pages.
organization_urlpatterns = []
if apps.is_installed("organizations"):
    organization_urlpatterns = [
        path("account/organizations/", include("mvp_accounts.organizations.urls")),
    ]

urlpatterns = [
    path("", OverviewView.as_view(), name="overview"),
    path("account/tokens/", include("mvp_accounts.tokens.urls")),
    *organization_urlpatterns,
    path("", include("mvp.urls")),
    path("__reload__/", include("django_browser_reload.urls")),
]

__all__ = ["urlpatterns"]
