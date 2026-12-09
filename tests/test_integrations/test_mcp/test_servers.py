"""The mirror of ``mvp_accounts/integrations/mcp/servers.py``."""

import ast
import logging
from pathlib import Path

import pytest
from django.urls import reverse
from django_mcpz.oauth.auth import oauth_auth
from django_mcpz.oauth.models import (
    AccessToken,
    AuthorizationCode,
    Client,
    RefreshToken,
)
from django_mcpz.server import Icon, MCPServer

import mvp_accounts.integrations.mcp as mcp_app
from mvp_accounts.integrations.mcp import servers
from tests.factories import UserFactory


class TestEndpointName:
    def test_it_defaults_to_mcp(self) -> None:
        assert servers.endpoint_name() == "mcp"

    def test_the_setting_names_another(self, settings) -> None:
        settings.MVP_ACCOUNTS_MCP_ENDPOINT = "assistant-server"

        assert servers.endpoint_name() == "assistant-server"


class TestConfiguredServerDetails:
    def test_the_address_is_absolute_and_the_title_is_the_servers(self, rf) -> None:
        details = servers.ConfiguredServer().details(rf.get("/"))

        assert details == {
            "server_url": "http://testserver/mcp",
            "server_title": "django-mvp-accounts demo",
        }

    def test_a_server_without_a_title_is_named_by_its_name(
        self, rf, monkeypatch
    ) -> None:
        monkeypatch.setattr(
            servers,
            "resolve_mcp_server",
            lambda path: MCPServer(name="plain-server", version="1", auth=oauth_auth),
        )

        details = servers.ConfiguredServer().details(rf.get("/"))

        assert details["server_title"] == "plain-server"

    def test_another_url_name_through_the_setting_gives_its_address(
        self, rf, settings
    ) -> None:
        settings.MVP_ACCOUNTS_MCP_ENDPOINT = "overview"

        details = servers.ConfiguredServer().details(rf.get("/"))

        assert details["server_url"] == f"http://testserver{reverse('overview')}"
        assert details["server_title"] == ""

    def test_a_name_that_does_not_reverse_gives_nothing(self, rf, settings) -> None:
        settings.MVP_ACCOUNTS_MCP_ENDPOINT = "no-such-server"

        assert servers.ConfiguredServer().details(rf.get("/")) == {}


HOST = "assistant.example.org"


def build_server(title: str | None = "Notes") -> MCPServer:
    """Return a server behind the OAuth check, with an icon, and four tools."""
    server = MCPServer(
        name="notes",
        title=title,
        version="1",
        auth=oauth_auth,
        icons=[Icon(path="/icon.png")],
    )

    @server.tool(
        title="Read notes",
        description="Lists notes.",
        read_only=True,
        icons=[Icon(path="/read.png")],
    )
    def read_notes(request) -> dict:
        return {}

    @server.tool(description="Adds a note.")
    def add_note(request) -> dict:
        return {}

    @server.tool(title="Staff only", description="Hidden.", permission=lambda r: False)
    def staff_only(request) -> dict:
        return {}

    return server


@pytest.fixture
def listing(rf, settings, monkeypatch, db):
    """Return a function listing a server's tools for a signed-in person."""
    settings.ALLOWED_HOSTS = [HOST]

    def tools_of(server: MCPServer | None, user=None) -> list[dict]:
        monkeypatch.setattr(servers, "resolve_mcp_server", lambda path: server)
        request = rf.get("/account/assistant/", HTTP_HOST=HOST, secure=True)
        request.user = user or UserFactory()
        return servers.ConfiguredServer().tools(request)

    return tools_of


class TestConfiguredServerTools:
    def test_each_permitted_tool_is_listed_in_order_with_whether_it_changes(
        self, listing
    ) -> None:
        tools = listing(build_server())

        assert [(tool["title"], tool["changes"]) for tool in tools] == [
            ("Read notes", False),
            ("Add note", True),
        ]
        assert tools[0]["description"] == "Lists notes."

    def test_a_tool_the_person_lacks_permission_for_is_absent(self, listing) -> None:
        titles = [tool["title"] for tool in listing(build_server())]

        assert "Staff only" not in titles

    def test_the_resource_names_the_server_to_list(
        self, rf, settings, monkeypatch, db
    ) -> None:
        settings.ALLOWED_HOSTS = [HOST]
        asked = []
        monkeypatch.setattr(
            servers,
            "resolve_mcp_server",
            lambda path: asked.append(path) or build_server(),
        )
        request = rf.get("/", HTTP_HOST=HOST)
        request.user = UserFactory()

        servers.ConfiguredServer().tools(request, f"https://{HOST}/other/mcp")

        assert asked == ["/other/mcp"]

    def test_the_servers_own_auth_is_left_in_place(self, listing) -> None:
        server = build_server()

        listing(server)

        assert server.auth is oauth_auth

    def test_nothing_is_written_to_the_assistant_tables(self, listing) -> None:
        tables = (AccessToken, RefreshToken, AuthorizationCode, Client)
        before = [table.objects.count() for table in tables]

        listing(build_server())

        assert [table.objects.count() for table in tables] == before

    def test_a_server_that_cannot_be_found_gives_no_tools(self, listing) -> None:
        assert listing(None) == []

    def test_a_name_that_does_not_reverse_gives_no_tools(
        self, rf, settings, db
    ) -> None:
        settings.MVP_ACCOUNTS_MCP_ENDPOINT = "no-such-server"
        request = rf.get("/")
        request.user = UserFactory()

        assert servers.ConfiguredServer().tools(request) == []

    def test_a_permission_that_reads_the_token_gives_no_tools_and_is_logged(
        self, listing, caplog
    ) -> None:
        server = build_server()

        @server.tool(
            description="Needs a token.",
            permission=lambda request: request.mcp_token.scopes,
        )
        def needs_token(request) -> dict:
            return {}

        with caplog.at_level(logging.WARNING, logger=servers.__name__):
            tools = listing(server)

        assert tools == []
        assert caplog.records

    def test_a_host_the_site_does_not_allow_gives_no_tools(
        self, listing, settings
    ) -> None:
        server = build_server()
        listing(server)
        settings.ALLOWED_HOSTS = ["elsewhere.example.org"]

        assert listing(server) == []


class TestAppSource:
    def test_no_module_reads_an_attribute_that_starts_with_an_underscore(self) -> None:
        found = []
        for source in Path(mcp_app.__file__).parent.rglob("*.py"):
            for node in ast.walk(ast.parse(source.read_text())):
                if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
                    found.append(f"{source.name}:{node.lineno}")

        assert found == []
