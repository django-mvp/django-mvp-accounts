"""URL configuration for the demo project."""

from django.apps import apps
from django.urls import include, path

from demo.api import WhoAmIView
from demo.views import OutboxView, OverviewView, WorkingInView

urlpatterns = [
    path("", OverviewView.as_view(), name="overview"),
    path("outbox/", OutboxView.as_view(), name="outbox"),
    path("api/whoami/", WhoAmIView.as_view(), name="api-whoami"),
    path("accounts/", include("allauth.urls")),
    path("account/tokens/", include("mvp_accounts.tokens.urls")),
]

# The assistant pages and the server they connect to exist only where the
# project installs them, so the demo still starts without django-mcpz. They come
# ahead of django-mvp's routes.
assistant_urlpatterns = []
if apps.is_installed("mvp_accounts.integrations.mcp"):
    from demo.assistant import server

    assistant_urlpatterns = [
        path("account/assistant/", include("mvp_accounts.integrations.mcp.urls")),
        path("mcp", server, name="mcp"),
        path("oauth/", include("django_mcpz.oauth.urls")),
        path("", include("django_mcpz.oauth.wellknown")),
    ]

urlpatterns += assistant_urlpatterns

# The organisation pages exist only where django-organizations is installed.
organization_urlpatterns = []
if apps.is_installed("organizations"):
    organization_urlpatterns = [
        path("account/organizations/", include("mvp_accounts.organizations.urls")),
        path("working-in/", WorkingInView.as_view(), name="working_in"),
    ]

urlpatterns += organization_urlpatterns

urlpatterns += [
    path("", include("mvp.urls")),
    path("__reload__/", include("django_browser_reload.urls")),
]
