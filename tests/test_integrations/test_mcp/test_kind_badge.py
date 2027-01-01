"""The badge that says where an assistant's name comes from.

The subject is ``cotton/mvp_accounts/assistant/kind.html``, a component the
consent page and the connection row share, so the module mirrors no source file.
"""

import pytest
from bs4 import BeautifulSoup

from mvp_accounts.integrations.mcp.clients import ClientKind

COMPONENT = (
    "<c-mvp_accounts.assistant.kind :kind='kind' host='{host}' label='{label}' />"
)


@pytest.fixture
def draw(render):
    def draw_badge(kind: ClientKind, host: str = "", label: str = "") -> BeautifulSoup:
        source = COMPONENT.format(host=host, label=label)
        return BeautifulSoup(render(source, kind=kind), "html.parser")

    return draw_badge


class TestKindBadge:
    def test_a_published_kind_names_the_host_that_publishes_the_name(
        self, draw
    ) -> None:
        page = draw(ClientKind.PUBLISHED, host="assistant.example.com")

        assert "assistant.example.com" in page.select_one("[data-source]").get_text()

    def test_a_self_registered_kind_shows_the_label_it_is_given(self, draw) -> None:
        page = draw(ClientKind.SELF_REGISTERED, label="other.example.org")

        assert "other.example.org" in page.select_one("[data-source]").get_text()

    def test_a_self_registered_kind_shows_something_without_a_label(
        self, draw
    ) -> None:
        page = draw(ClientKind.SELF_REGISTERED)

        assert page.select_one("[data-source]").get_text(strip=True)
