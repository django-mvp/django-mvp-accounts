"""The Account Center's AI assistant pages.

    path("account/assistant/", include("mvp_accounts.integrations.mcp.urls")),
"""

from django.urls import path

from mvp_accounts.integrations.mcp import views

urlpatterns = [
    path("", views.AssistantView.as_view(), name="account_assistant"),
    path("<int:pk>/access/", views.AccessView.as_view(), name="account_assistant_access"),
    path("<int:pk>/disconnect/", views.DisconnectView.as_view(), name="account_assistant_disconnect"),
]
