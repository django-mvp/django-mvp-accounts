"""The mirror of ``mvp_accounts/integrations/mcp/views.py``."""

from datetime import timedelta

from bs4 import BeautifulSoup
from django.urls import reverse
from django.utils import timezone

from tests.factories import ClientFactory, UserFactory
from tests.test_integrations.test_mcp.test_connections import approve, issue


class TestAssistantView:
    def test_someone_not_signed_in_is_sent_to_sign_in(self, client, db) -> None:
        path = reverse("account_assistant")

        response = client.get(path)

        assert response.status_code == 302
        assert response["Location"] == f"{reverse('account_login')}?next={path}"

    def test_a_signed_in_person_sees_the_page(self, signed_in_client) -> None:
        response = signed_in_client.get(reverse("account_assistant"))

        assert response.status_code == 200
        assert b"data-connections" in response.content

    def test_the_page_is_never_cached(self, signed_in_client) -> None:
        response = signed_in_client.get(reverse("account_assistant"))

        assert "no-store" in response["Cache-Control"]


class TestAssistantViewConnections:
    def test_each_connection_of_the_person_is_a_row(self, signed_in_client) -> None:
        clients = [ClientFactory(), ClientFactory()]
        for number, client in enumerate(clients):
            when = timezone.now() - timedelta(days=number + 1)
            issue(approve(signed_in_client.user, client, created_at=when))

        response = signed_in_client.get(reverse("account_assistant"))

        rows = BeautifulSoup(response.content, "html.parser").select(
            "[data-connection]"
        )
        assert [row["id"] for row in rows] == [f"connection-{c.pk}" for c in clients]
        assert [c.client for c in response.context["connections"]] == clients

    def test_another_persons_connection_is_not_a_row(self, signed_in_client) -> None:
        issue(approve(UserFactory(), ClientFactory()))

        response = signed_in_client.get(reverse("account_assistant"))

        soup = BeautifulSoup(response.content, "html.parser")
        assert not soup.select("[data-connection]")

    def test_with_none_connected_the_page_still_renders_its_card(
        self, signed_in_client
    ) -> None:
        response = signed_in_client.get(reverse("account_assistant"))

        soup = BeautifulSoup(response.content, "html.parser")
        assert response.status_code == 200
        assert soup.select("[data-connections]")
        assert not soup.select("[data-connections-list]")
