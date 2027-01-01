"""The mirror of ``mvp_accounts/integrations/mcp/clients.py``."""

import pytest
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
