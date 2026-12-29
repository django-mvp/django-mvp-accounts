"""The Account Center's AI assistant pages."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404, HttpResponseRedirect
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from mvp.views import MVPTemplateView

from mvp_accounts.integrations.mcp.connections import Connection
from mvp_accounts.integrations.mcp.servers import ConfiguredServer


@method_decorator(never_cache, name="dispatch")
class AssistantView(LoginRequiredMixin, MVPTemplateView):
    """What is connected to the signed-in person's account, and how to connect more."""

    template_name = "mvp_accounts/assistant/index.html"
    page_title = _("AI assistant")
    page_lead = _("The AI assistants you have connected to your account.")

    def get_context_data(self, **kwargs):
        """Add the signed-in person's connections and the server's address."""
        context = super().get_context_data(**kwargs)
        context["connections"] = Connection.for_user(self.request.user)
        context.update(ConfiguredServer().details(self.request))
        return context


@method_decorator(never_cache, name="dispatch")
class DisconnectView(LoginRequiredMixin, MVPTemplateView):
    """Confirm, then revoke every token of one connection."""

    template_name = "mvp_accounts/assistant/disconnect.html"
    page_title = _("Disconnect an assistant")

    def get_connection(self) -> Connection:
        """Return the signed-in person's connection named in the address.

        Returns:
            The connection to the client whose key is in the address.

        Raises:
            Http404: When the person has no such connection.
        """
        connection = Connection.get(self.request.user, self.kwargs["pk"])
        if connection is None:
            raise Http404
        return connection

    def get_context_data(self, **kwargs):
        """Add the connection being confirmed and the server's address."""
        context = super().get_context_data(**kwargs)
        context["connection"] = self.get_connection()
        context.update(ConfiguredServer().details(self.request))
        return context

    def post(self, request, *args, **kwargs):
        """Disconnect the assistant and return to the AI assistant page."""
        connection = self.get_connection()
        connection.disconnect()
        messages.success(
            request,
            gettext("%(name)s is disconnected. Its next request will be refused.")
            % {"name": connection.name},
        )
        return HttpResponseRedirect(reverse("account_assistant"))
