"""App configuration for the MCP integration."""

from django.apps import AppConfig
from django.core.checks import Tags, register
from django.utils.translation import gettext_lazy as _


class McpIntegrationConfig(AppConfig):
    """What a project gets when it adds the MCP integration to INSTALLED_APPS."""

    name = "mvp_accounts.integrations.mcp"
    label = "mvp_accounts_mcp"
    verbose_name = _("Accounts: AI assistant")

    def ready(self) -> None:
        """Connect the system check for the endpoint setting."""
        from mvp_accounts.integrations.mcp import checks

        register(checks.check_endpoint, Tags.urls)
