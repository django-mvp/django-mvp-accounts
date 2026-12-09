"""The system check for the setting that names the project's MCP endpoint."""

from django.core.checks import CheckMessage, Warning  # noqa: A004
from django.urls import NoReverseMatch, reverse

from mvp_accounts.integrations.mcp import servers


def check_endpoint(app_configs, **kwargs) -> list[CheckMessage]:
    """Warn when the URL name in ``MVP_ACCOUNTS_MCP_ENDPOINT`` does not reverse.

    Args:
        app_configs: The app configs Django is checking, unused.
        **kwargs: Other arguments Django passes a check, unused.

    Returns:
        A warning naming the setting and the missing URL name, or nothing.
    """
    name = servers.endpoint_name()
    try:
        reverse(name)
    except NoReverseMatch:
        return [
            Warning(
                f"MVP_ACCOUNTS_MCP_ENDPOINT names the URL {name!r}, which does "
                "not exist.",
                hint="Set it to the URL name your MCP endpoint is routed under.",
                id="mvp_accounts_mcp.W001",
            )
        ]
    return []
