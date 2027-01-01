"""The demo's routes without the tokens pages, for a project that never routes them."""

from django.apps import apps
from django.urls import include, path

from demo.views import OutboxView, OverviewView

# Not ``demo.urls``, which imports the API.
organization_urlpatterns = []
if apps.is_installed("organizations"):
    organization_urlpatterns = [
        path("account/organizations/", include("mvp_accounts.organizations.urls")),
    ]

urlpatterns = [
    path("", OverviewView.as_view(), name="overview"),
    path("outbox/", OutboxView.as_view(), name="outbox"),
    path("accounts/", include("allauth.urls")),
    *organization_urlpatterns,
    path("", include("mvp.urls")),
    path("__reload__/", include("django_browser_reload.urls")),
]

__all__ = ["urlpatterns"]
