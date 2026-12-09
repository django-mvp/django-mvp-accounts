"""The mirror of ``mvp_accounts/integrations/mcp/servers.py``."""

from django.urls import reverse
from django_mcpz.oauth.auth import oauth_auth
from django_mcpz.server import MCPServer

from mvp_accounts.integrations.mcp import servers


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
