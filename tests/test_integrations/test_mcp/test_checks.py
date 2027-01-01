"""The mirror of ``mvp_accounts/integrations/mcp/checks.py``."""

from django.core.checks import Tags, run_checks

MISSING = "mvp_accounts_mcp.W001"
NOT_A_SERVER = "mvp_accounts_mcp.W002"
WRONG_ORDER = "mvp_accounts_mcp.W003"


def ids() -> list[str]:
    # Only the URL checks: the model checks query the database to learn what
    # it supports, and these tests have no database.
    return [
        message.id
        for message in run_checks(tags=[Tags.urls])
        if message.id.startswith("mvp_accounts_mcp.")
    ]


class TestEndpointCheck:
    def test_it_is_registered_and_names_the_setting_and_the_missing_url(
        self, settings
    ) -> None:
        settings.MVP_ACCOUNTS_MCP_ENDPOINT = "no-such-server"

        (warning,) = [m for m in run_checks(tags=[Tags.urls]) if m.id == MISSING]

        assert "MVP_ACCOUNTS_MCP_ENDPOINT" in warning.msg
        assert "no-such-server" in warning.msg

    def test_a_name_that_reverses_to_a_server_raises_nothing(self, settings) -> None:
        settings.MVP_ACCOUNTS_MCP_ENDPOINT = "mcp"

        assert ids() == []

    def test_a_name_that_reverses_to_a_view_that_is_not_a_server_warns(
        self, settings
    ) -> None:
        settings.MVP_ACCOUNTS_MCP_ENDPOINT = "overview"

        assert ids() == [NOT_A_SERVER]

    def test_the_oauth_app_listed_before_this_one_warns(self, settings) -> None:
        apps = list(settings.INSTALLED_APPS)
        ours = "mvp_accounts.integrations.mcp"
        apps.remove(ours)
        apps.insert(apps.index("django_mcpz.oauth") + 1, ours)
        settings.INSTALLED_APPS = apps

        assert ids() == [WRONG_ORDER]
