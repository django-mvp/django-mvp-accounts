"""The Account Center's AI assistant pages."""

from urllib.parse import urlsplit

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404, HttpResponseRedirect
from django.urls import NoReverseMatch, reverse
from django.utils.decorators import method_decorator
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _l
from django.views.decorators.cache import never_cache
from django_mcpz.oauth import discovery
from mvp.views import MVPTemplateView

from mvp_accounts.integrations.mcp import connections


def assistant_settings() -> dict:
    return getattr(settings, "MVP_ACCOUNTS_ASSISTANT", {})


def mcp_server():
    """The project's django-mcpz server, found from its URL name."""
    try:
        path = reverse(assistant_settings().get("server_url_name", "mcp"))
    except NoReverseMatch:
        return None
    return discovery.resolve_mcp_server(path)


def server_details(request) -> dict:
    """The MCP server's address and title, for the how-to-connect section."""
    url_name = assistant_settings().get("server_url_name", "mcp")
    try:
        path = reverse(url_name)
    except NoReverseMatch:
        return {}
    server = discovery.resolve_mcp_server(path)
    title = ""
    if server is not None:
        info = server.server_info_for(request)
        title = info.get("title", info.get("name", ""))
    return {"server_url": request.build_absolute_uri(path), "server_title": title}


@method_decorator(never_cache, name="dispatch")
class AssistantView(LoginRequiredMixin, MVPTemplateView):
    """What is connected, and how to connect another."""

    template_name = "mvp_accounts/assistant/index.html"
    page_title = _l("AI assistant")
    page_lead = _l("The AI assistants you have connected to your account.")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        found = connections.connections_for(self.request.user)
        context.update(
            connections=found,
            **server_details(self.request),
        )
        return context


class ConnectionMixin(LoginRequiredMixin):
    def get_connection(self):
        connection = connections.connection_for(self.request.user, self.kwargs["pk"])
        if connection is None:
            raise Http404
        return connection


@method_decorator(never_cache, name="dispatch")
class DisconnectView(ConnectionMixin, MVPTemplateView):
    """Confirm, then revoke every token of one connection."""

    template_name = "mvp_accounts/assistant/disconnect.html"
    page_title = _l("Disconnect an assistant")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["connection"] = self.get_connection()
        return context

    def post(self, request, pk):
        connection = self.get_connection()
        connections.disconnect(request.user, connection.client)
        messages.success(
            request,
            _("%(name)s is disconnected. Its next request will be refused.") % {"name": connection.name},
        )
        return HttpResponseRedirect(reverse("account_assistant"))

