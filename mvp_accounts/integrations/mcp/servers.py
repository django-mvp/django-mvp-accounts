"""The MCP server this project serves, found from the setting that names it."""

import copy
import json
import logging
from http import HTTPStatus
from urllib.parse import urlsplit

from django.conf import settings
from django.http import HttpRequest

# The listing is the server's own ``tools/list`` answer, which only the server's
# view produces. Building the request it reads with Django's test request
# factory is the one way to make that request without a connection (D14).
from django.test import RequestFactory
from django.urls import NoReverseMatch, reverse
from django_mcpz.oauth.auth import oauth_auth
from django_mcpz.oauth.discovery import resolve_mcp_server
from django_mcpz.server import (
    META_CLIENT_CAPABILITIES,
    META_PROTOCOL_VERSION,
    PROTOCOL_VERSION,
    public,
)

__all__ = ["ConfiguredServer"]

logger = logging.getLogger(__name__)


class ConfiguredServer:
    """The MCP server the project's setting names."""

    def __init__(self) -> None:
        """Read the URL name of the endpoint from the setting."""
        self.name = self.endpoint_name()

    @classmethod
    def endpoint_name(cls) -> str:
        """Return the URL name of the project's MCP endpoint.

        Returns:
            The value of ``MVP_ACCOUNTS_MCP_ENDPOINT``, ``"mcp"`` when it is unset.
        """
        return getattr(settings, "MVP_ACCOUNTS_MCP_ENDPOINT", "mcp")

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

    def tools(self, request: HttpRequest, resource: str = "") -> list[dict]:
        """Return the tools the signed-in person's assistant can use.

        The list is the server's own ``tools/list`` answer, asked of a copy of
        the server whose ``auth`` lets the request in. That check wants an
        assistant's bearer token, which a signed-in page does not have. It is
        skipped only for a server whose check the person's approval satisfies:
        one behind django-mcpz's OAuth check, or a public one. Any other server
        lists nothing. Each tool's permission still runs against
        ``request.user``, and no token is issued or stored.

        Args:
            request: The signed-in request the page is drawn for.
            resource: The address of the server to list, as the consent page
                carries it. The project's own server when empty.

        Returns:
            One dict per tool, in the server's order: ``title``,
            ``description`` and ``changes`` (False for a tool that only
            reads). Empty when the server cannot be found, its own access check
            is neither the OAuth check nor public, or its listing fails.
        """
        try:
            path = urlsplit(resource).path if resource else reverse(self.name)
        except NoReverseMatch:
            return []
        server = resolve_mcp_server(path)
        if server is None:
            return []
        if server.auth not in (oauth_auth, public):
            logger.debug(
                "The tools of %s are not listed: its access check is not one an "
                "approval satisfies.",
                path,
            )
            return []
        listing = copy.copy(server)
        listing.auth = lambda listing_request: None
        try:
            response = listing(self.listing_request(request, path))
            if response.status_code != HTTPStatus.OK:
                logger.warning(
                    "The tool listing for %s answered %s.", path, response.status_code
                )
                return []
            answer = json.loads(response.content)
            return [self.describe(tool) for tool in answer["result"]["tools"]]
        except Exception:
            logger.warning("The tool listing for %s failed.", path, exc_info=True)
            return []

    def listing_request(self, request: HttpRequest, path: str) -> HttpRequest:
        """Build the ``tools/list`` request, on the signed-in request's host.

        Args:
            request: The signed-in request.
            path: The server's path.

        Returns:
            A POST to the server for this person. It carries the host and
            scheme of ``request``, because the server draws the address of an
            icon from them.
        """
        body = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/list",
            "params": {
                "_meta": {
                    META_PROTOCOL_VERSION: PROTOCOL_VERSION,
                    META_CLIENT_CAPABILITIES: {},
                }
            },
        }
        built = RequestFactory(
            headers={
                "MCP-Protocol-Version": PROTOCOL_VERSION,
                "Mcp-Method": "tools/list",
            }
        ).post(
            path,
            data=json.dumps(body),
            content_type="application/json",
            secure=request.is_secure(),
            HTTP_HOST=request.get_host(),
        )
        built.user = request.user
        return built

    def describe(self, tool: dict) -> dict:
        """Return a tool as the pages show it.

        Args:
            tool: One entry of the server's ``tools/list`` answer.

        Returns:
            ``title`` (the tool's, else its name made readable),
            ``description`` and ``changes``.
        """
        annotations = tool.get("annotations") or {}
        title = (
            tool.get("title")
            or annotations.get("title")
            or tool["name"].replace("_", " ").capitalize()
        )
        return {
            "title": title,
            "description": tool.get("description", ""),
            "changes": not annotations.get("readOnlyHint", False),
        }
