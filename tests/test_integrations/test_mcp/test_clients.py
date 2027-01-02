"""The mirror of ``mvp_accounts/integrations/mcp/clients.py``."""

import pytest
from bs4 import BeautifulSoup
from django_mcpz.oauth.conf import LOCAL_HOSTS
from django_mcpz.oauth.models import Client

from mvp_accounts.integrations.mcp.clients import ClientKind


@pytest.fixture
def self_registered_client() -> Client:
    return Client(kind=Client.Kind.REGISTERED, client_id="abc")


class TestClientKindOf:
    def test_a_client_with_a_published_document_is_published(
        self, published_client
    ) -> None:
        assert ClientKind.of(published_client, ["localhost"]) is ClientKind.PUBLISHED

    def test_a_self_registered_client_sent_to_another_site_is_self_registered(
        self, self_registered_client
    ) -> None:
        kind = ClientKind.of(self_registered_client, ["other.example.org"])

        assert kind is ClientKind.SELF_REGISTERED

    @pytest.mark.parametrize("host", sorted(LOCAL_HOSTS))
    def test_a_self_registered_client_sent_to_this_computer_is_local(
        self, self_registered_client, host
    ) -> None:
        assert ClientKind.of(self_registered_client, [host]) is ClientKind.LOCAL

    def test_one_remote_address_among_local_ones_makes_it_self_registered(
        self, self_registered_client
    ) -> None:
        kind = ClientKind.of(self_registered_client, ["localhost", "other.example.org"])

        assert kind is ClientKind.SELF_REGISTERED

    def test_a_client_with_no_address_is_never_local(
        self, self_registered_client
    ) -> None:
        assert ClientKind.of(self_registered_client, []) is ClientKind.SELF_REGISTERED


class TestClientKindDisplay:
    def test_each_kind_has_its_own_source_value(self) -> None:
        assert [kind.source for kind in ClientKind] == [
            "published",
            "local",
            "self_registered",
        ]

    def test_each_kind_has_its_own_icon_name(self) -> None:
        assert len({kind.icon for kind in ClientKind}) == len(ClientKind)

    def test_each_kind_names_a_colour(self) -> None:
        assert all(isinstance(kind.colour, str) for kind in ClientKind)


class TestClientKindPublisher:
    def test_a_published_client_is_published_by_the_host_of_its_id(
        self, published_client
    ) -> None:
        assert ClientKind.publisher(published_client) == "assistant.example.com"

    def test_a_self_registered_client_has_no_publisher(
        self, self_registered_client
    ) -> None:
        assert ClientKind.publisher(self_registered_client) == ""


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
    """The badge component, ``cotton/mvp_accounts/assistant/kind.html``."""

    def test_a_published_kind_names_the_host_that_publishes_the_name(
        self, draw
    ) -> None:
        page = draw(ClientKind.PUBLISHED, host="assistant.example.com")

        assert "assistant.example.com" in page.select_one("[data-source]").get_text()

    def test_a_self_registered_kind_shows_the_label_it_is_given(self, draw) -> None:
        page = draw(ClientKind.SELF_REGISTERED, label="other.example.org")

        assert "other.example.org" in page.select_one("[data-source]").get_text()

    def test_a_self_registered_kind_shows_something_without_a_label(self, draw) -> None:
        page = draw(ClientKind.SELF_REGISTERED)

        assert page.select_one("[data-source]").get_text(strip=True)
