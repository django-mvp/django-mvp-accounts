"""URL configuration for the demo project."""

from django.urls import include, path

from demo.api import WhoAmIView
from demo.assistant import server
from demo.views import OutboxView, OverviewView

urlpatterns = [
    path("", OverviewView.as_view(), name="overview"),
    path("outbox/", OutboxView.as_view(), name="outbox"),
    path("api/whoami/", WhoAmIView.as_view(), name="api-whoami"),
    path("accounts/", include("allauth.urls")),
    path("account/tokens/", include("mvp_accounts.tokens.urls")),
    path("account/assistant/", include("mvp_accounts.integrations.mcp.urls")),
    path("mcp", server, name="mcp"),
    path("oauth/", include("mvp_accounts.integrations.mcp.oauth_urls")),
    path("", include("django_mcpz.oauth.wellknown")),
    path("", include("mvp.urls")),
    path("__reload__/", include("django_browser_reload.urls")),
]
