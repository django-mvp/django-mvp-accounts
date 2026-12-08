"""App config for the MCP integration."""

from django.apps import AppConfig


class McpIntegrationConfig(AppConfig):
    name = "mvp_accounts.integrations.mcp"
    label = "mvp_accounts_mcp"
    verbose_name = "Accounts: AI assistant"
