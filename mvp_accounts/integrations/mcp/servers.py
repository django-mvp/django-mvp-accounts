"""The MCP server this project serves, found from the setting that names it."""

from django.conf import settings
from django.http import HttpRequest
from django.urls import NoReverseMatch, reverse
from django_mcpz.oauth.discovery import resolve_mcp_server


def endpoint_name() -> str:
    """Return the URL name of the project's MCP endpoint.

    Returns:
        The value of ``MVP_ACCOUNTS_MCP_ENDPOINT``, ``"mcp"`` when it is unset.
    """
    return getattr(settings, "MVP_ACCOUNTS_MCP_ENDPOINT", "mcp")


class ConfiguredServer:
    """The MCP server the project's setting names."""

    def __init__(self) -> None:
        """Read the URL name of the endpoint from the setting."""
        self.name = endpoint_name()

    def details(self, request: HttpRequest) -> dict[str, str]:
        """Return what the how-to-connect section shows about the server.

        Args:
            request: The request the page is drawn for.

        Returns:
            ``server_url``, the absolute address, and ``server_title``, the
            server's title or else its name (empty when no MCP server is routed
            there). An empty dict when the setting names no URL.
        """
        try:
            path = reverse(self.name)
        except NoReverseMatch:
            return {}
        server = resolve_mcp_server(path)
        title = ""
        if server is not None:
            info = server.server_info_for(request)
            title = info.get("title", info.get("name", ""))
        return {"server_url": request.build_absolute_uri(path), "server_title": title}
