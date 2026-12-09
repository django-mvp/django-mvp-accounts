"""The mirror of ``mvp_accounts/integrations/mcp/checks.py``."""

from django.core.checks import run_checks

CHECK_ID = "mvp_accounts_mcp.W001"


def endpoint_warnings() -> list:
    return [message for message in run_checks() if message.id == CHECK_ID]


class TestEndpointCheck:
    def test_it_is_registered_and_names_the_setting_and_the_missing_url(
        self, settings
    ) -> None:
        settings.MVP_ACCOUNTS_MCP_ENDPOINT = "no-such-server"

        (warning,) = endpoint_warnings()

        assert "MVP_ACCOUNTS_MCP_ENDPOINT" in warning.msg
        assert "no-such-server" in warning.msg

    def test_a_name_that_reverses_raises_nothing(self, settings) -> None:
        settings.MVP_ACCOUNTS_MCP_ENDPOINT = "overview"

        assert endpoint_warnings() == []
