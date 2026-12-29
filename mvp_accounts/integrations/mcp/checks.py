"""The system checks for the setting that names the project's MCP endpoint."""

from django.apps import apps
from django.core.checks import CheckMessage, Warning  # noqa: A004
from django.urls import NoReverseMatch, reverse
from django_mcpz.oauth.discovery import resolve_mcp_server

from mvp_accounts.integrations.mcp.apps import McpIntegrationConfig
from mvp_accounts.integrations.mcp.servers import ConfiguredServer

OAUTH_APP = "django_mcpz.oauth"


def check_endpoint(app_configs, **kwargs) -> list[CheckMessage]:
    """Warn when the MCP endpoint is missing, not a server, or its app is misplaced.

    Args:
        app_configs: The app configs Django is checking, unused.
        **kwargs: Other arguments Django passes a check, unused.

    Returns:
        A warning for each of these that holds: no URL has the name in
        ``MVP_ACCOUNTS_MCP_ENDPOINT`` (``mvp_accounts_mcp.W001``), the URL it
        names is not an MCP server (``mvp_accounts_mcp.W002``), and
        ``django_mcpz.oauth`` comes before this app in ``INSTALLED_APPS``
        (``mvp_accounts_mcp.W003``).
    """
    messages: list[CheckMessage] = []
    name = ConfiguredServer.endpoint_name()
    try:
        path = reverse(name)
    except NoReverseMatch:
        messages.append(
            Warning(
                f"No URL is named {name!r} (MVP_ACCOUNTS_MCP_ENDPOINT, default 'mcp').",
                hint="Set MVP_ACCOUNTS_MCP_ENDPOINT to the URL name your MCP "
                "endpoint is routed under.",
                id="mvp_accounts_mcp.W001",
            )
        )
    else:
        if resolve_mcp_server(path) is None:
            messages.append(
                Warning(
                    f"The URL named {name!r} (MVP_ACCOUNTS_MCP_ENDPOINT, default "
                    "'mcp') is not an MCP server.",
                    hint="Set MVP_ACCOUNTS_MCP_ENDPOINT to the URL name of a view "
                    "that serves an MCPServer.",
                    id="mvp_accounts_mcp.W002",
                )
            )
    installed = [config.name for config in apps.get_app_configs()]
    if OAUTH_APP in installed and installed.index(OAUTH_APP) < installed.index(
        McpIntegrationConfig.name
    ):
        messages.append(
            Warning(
                f"{OAUTH_APP!r} comes before {McpIntegrationConfig.name!r} in "
                "INSTALLED_APPS, so django-mcpz's unstyled consent page is drawn.",
                hint=f"List {McpIntegrationConfig.name!r} before {OAUTH_APP!r}.",
                id="mvp_accounts_mcp.W003",
            )
        )
    return messages
