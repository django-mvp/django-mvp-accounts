"""The Account Center's AI assistant pages.

A project includes them where its Account Center lives::

    (path("account/assistant/", include("mvp_accounts.integrations.mcp.urls")),)
"""

from django.urls import path

from mvp_accounts.integrations.mcp import views

urlpatterns = [
    path("", views.AssistantView.as_view(), name="account_assistant"),
    path(
        "<int:pk>/disconnect/",
        views.DisconnectView.as_view(),
        name="account_assistant_disconnect",
    ),
]
