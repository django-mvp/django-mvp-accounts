"""The MCP server this project serves, found from the setting that names it."""

from django.conf import settings


def endpoint_name() -> str:
    """Return the URL name of the project's MCP endpoint.

    Returns:
        The value of ``MVP_ACCOUNTS_MCP_ENDPOINT``, ``"mcp"`` when it is unset.
    """
    return getattr(settings, "MVP_ACCOUNTS_MCP_ENDPOINT", "mcp")
