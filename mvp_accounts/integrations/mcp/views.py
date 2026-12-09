"""The Account Center's AI assistant pages."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils.decorators import method_decorator
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from mvp.views import MVPTemplateView


@method_decorator(never_cache, name="dispatch")
class AssistantView(LoginRequiredMixin, MVPTemplateView):
    """What is connected to the signed-in person's account, and how to connect more."""

    template_name = "mvp_accounts/assistant/index.html"
    page_title = _("AI assistant")
    page_lead = _("The AI assistants you have connected to your account.")
