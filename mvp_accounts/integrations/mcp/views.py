"""The consent page's choice, and the Account Center's AI assistant pages."""

from urllib.parse import urlsplit

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404, HttpResponseRedirect
from django.urls import NoReverseMatch, reverse
from django.utils.decorators import method_decorator
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _l
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django_mcpz.oauth import discovery
from django_mcpz.oauth import views as oauth_views
from mvp.views import MVPTemplateView

from mvp_accounts.integrations.mcp import connections
from mvp_accounts.integrations.mcp.access import CHANGE, READ, scope_for, wording


@login_not_required
@csrf_exempt
def authorize(request):
    """django-mcpz's authorize endpoint, with the person's choice as the code's scope.

    django-mcpz takes the scope from the request's query string. When the person
    presses Allow, the query's scope is replaced by the one their choice stands
    for, so the code, and every token issued from it, carries what they chose.
    Everything else is django-mcpz's, unchanged.
    """
    if request.method == "POST" and request.POST.get("decision") == "allow":
        query = request.GET.copy()
        query["scope"] = scope_for(request.POST.get("access"))
        request.GET = query
    return oauth_views.authorize(request)


def assistant_settings() -> dict:
    return getattr(settings, "MVP_ACCOUNTS_ASSISTANT", {})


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
    """What is connected, what each may do, and how to connect another."""

    template_name = "mvp_accounts/assistant/index.html"
    page_title = _l("AI assistant")
    page_lead = _l("The assistants you have connected to your account, and what each may do.")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        found = connections.connections_for(self.request.user)
        context.update(
            connections=found,
            names_repeat={c.name for c in found if [d.name for d in found].count(c.name) > 1},
            read_only_wording=wording("read_only"),
            change_wording=wording("change"),
            **server_details(self.request),
        )
        return context


class ConnectionMixin(LoginRequiredMixin):
    def get_connection(self):
        connection = connections.connection_for(self.request.user, self.kwargs["pk"])
        if connection is None:
            raise Http404
        return connection


class AccessView(ConnectionMixin, MVPTemplateView):
    """Change a connection between Read-only and Read and change."""

    http_method_names = ["post"]

    def post(self, request, pk):
        connection = self.get_connection()
        choice = CHANGE if request.POST.get("access") == CHANGE else READ
        connections.set_choice(request.user, connection.client, choice)
        if choice == CHANGE:
            message = _("%(name)s can now read and change things when you ask.")
        else:
            message = _("%(name)s can now only read.")
        messages.success(request, message % {"name": connection.name})
        return HttpResponseRedirect(reverse("account_assistant") + f"#connection-{connection.pk}")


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


def redirect_label(uri: str) -> str:
    return urlsplit(uri).hostname or uri
