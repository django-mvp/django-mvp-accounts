"""The demo project's pages."""

from django.conf import settings
from django.http import Http404
from mvp.views import MVPTemplateView

from demo.models import SentMessage
from mvp_accounts.organizations.current import get_current_organization


class OverviewView(MVPTemplateView):
    """What this package is, and what it puts on a page."""

    template_name = "demo/overview.html"
    page_title = "Overview"
    page_lead = "What this package puts on a page"
    breadcrumbs = [{"text": "Overview"}]


class OutboxView(MVPTemplateView):
    """What the demo would have sent, newest first.

    Only exists with DEBUG on. It shows sign-in codes and password reset links
    to anyone who opens it, which is the point in a demo and nowhere else.
    """

    template_name = "demo/outbox.html"
    page_title = "Outbox"
    page_lead = "The emails and text messages the demo would have sent"
    breadcrumbs = [{"text": "Outbox"}]

    def dispatch(self, request, *args, **kwargs):
        """Hide the outbox unless DEBUG is on."""
        if not settings.DEBUG:
            raise Http404
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        """Add the twenty newest messages."""
        return super().get_context_data(
            messages_sent=SentMessage.objects.all()[:20], **kwargs
        )


class WorkingInView(MVPTemplateView):
    """The organisation the person is working in, as a view of the project reads it."""

    template_name = "demo/working_in.html"
    page_title = "Working in"
    page_lead = "The organisation this person works in"
    breadcrumbs = [{"text": "Working in"}]

    def get_context_data(self, **kwargs):
        """Add what ``get_current_organization`` answers for this request."""
        return super().get_context_data(
            organization=get_current_organization(self.request), **kwargs
        )
