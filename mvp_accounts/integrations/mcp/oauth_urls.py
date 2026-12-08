"""django-mcpz's authorization server, with the consent page's choice kept as the scope.

Include it in place of ``django_mcpz.oauth.urls``:

    path("oauth/", include("mvp_accounts.integrations.mcp.oauth_urls")),
"""

from django.urls import path
from django_mcpz.oauth import views as oauth_views

from mvp_accounts.integrations.mcp import views

app_name = "django_mcpz_oauth"

urlpatterns = [
    path("authorize", views.authorize, name="authorize"),
    path("token", oauth_views.token, name="token"),
    path("register", oauth_views.register, name="register"),
    path("revoke", oauth_views.revoke, name="revoke"),
]
