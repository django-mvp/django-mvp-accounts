"""The mirror of ``mvp_accounts/integrations/mcp/servers.py``."""

from mvp_accounts.integrations.mcp import servers


class TestEndpointName:
    def test_it_defaults_to_mcp(self) -> None:
        assert servers.endpoint_name() == "mcp"

    def test_the_setting_names_another(self, settings) -> None:
        settings.MVP_ACCOUNTS_MCP_ENDPOINT = "assistant-server"

        assert servers.endpoint_name() == "assistant-server"
