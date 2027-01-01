"""The mirror of ``mvp_accounts/integrations/mcp/views.py``."""

from datetime import timedelta

import pytest
from bs4 import BeautifulSoup
from django.contrib.messages import SUCCESS, get_messages
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from mvp_accounts.integrations.mcp import servers
from tests.factories import ClientFactory, UserFactory, approve, build_server, issue


def soup_of(response) -> BeautifulSoup:
    return BeautifulSoup(response.content, "html.parser")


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

    def test_the_lead_is_drawn_under_the_title(self, signed_in_client) -> None:
        page = signed_in_client.get(reverse("account_assistant")).content.decode()

        lead = BeautifulSoup(page, "html.parser").select_one(
            ".page-title .mvp-page-lead"
        )
        assert lead is not None
        assert lead.get_text(strip=True)


class TestAssistantViewConnections:
    def test_each_connection_of_the_person_is_a_row(self, signed_in_client) -> None:
        clients = [ClientFactory(), ClientFactory()]
        for number, client in enumerate(clients):
            when = timezone.now() - timedelta(days=number + 1)
            issue(approve(signed_in_client.user, client, created_at=when))

        response = signed_in_client.get(reverse("account_assistant"))

        page = soup_of(response)
        rows = page.select("[data-connections-list] [data-connection]")
        assert [row["id"] for row in rows] == [f"connection-{c.pk}" for c in clients]
        assert [c.client for c in response.context["connections"]] == clients
        assert not soup_of(response).select("[data-empty]")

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
        assert soup.select("[data-empty]")
        assert not soup.select("[data-connections-list]")


class TestDisconnectView:
    @pytest.fixture
    def connected(self, signed_in_client):
        """A client the signed-in person has connected, with its two tokens."""
        client = ClientFactory()
        tokens = issue(approve(signed_in_client.user, client))
        return client, tokens

    def test_someone_not_signed_in_is_sent_to_sign_in(self, client, db) -> None:
        path = reverse("account_assistant_disconnect", args=[1])

        response = client.get(path)

        assert response.status_code == 302
        assert response["Location"] == f"{reverse('account_login')}?next={path}"

    def test_get_shows_the_confirmation_with_the_connection_plain(
        self, signed_in_client, connected
    ) -> None:
        mcp_client, tokens = connected
        path = reverse("account_assistant_disconnect", args=[mcp_client.pk])

        response = signed_in_client.get(path)

        soup = BeautifulSoup(response.content, "html.parser")
        assert response.status_code == 200
        [form] = [
            f
            for f in soup.select("form[method=post]")
            if f.select("[data-confirm-disconnect]")
        ]
        assert form["action"] == path
        assert form.select("button[type=submit]")
        assert soup.select("[data-disconnect-warning]")
        assert soup.select(f"#connection-{mcp_client.pk}")
        assert not soup.select("[data-disconnect]")
        assert "no-store" in response["Cache-Control"]
        for token in tokens:
            token.refresh_from_db()
            assert token.revoked_at is None

    def test_cancel_leads_back_to_the_page(self, signed_in_client, connected) -> None:
        mcp_client = connected[0]
        path = reverse("account_assistant_disconnect", args=[mcp_client.pk])

        response = signed_in_client.get(path)

        [cancel] = soup_of(response).select("a[data-cancel]")
        assert cancel["href"] == reverse("account_assistant")

    def test_post_revokes_and_returns_to_the_page_with_a_success_message(
        self, signed_in_client, connected
    ) -> None:
        mcp_client, tokens = connected
        path = reverse("account_assistant_disconnect", args=[mcp_client.pk])

        response = signed_in_client.post(path)

        assert response.status_code == 302
        assert response["Location"] == reverse("account_assistant")
        assert [m.level for m in get_messages(response.wsgi_request)] == [SUCCESS]
        for token in tokens:
            token.refresh_from_db()
            assert token.revoked_at is not None

    def test_post_without_a_csrf_token_is_refused(self, db, connected) -> None:
        mcp_client, tokens = connected
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(tokens[0].user)

        response = strict.post(
            reverse("account_assistant_disconnect", args=[mcp_client.pk])
        )

        assert response.status_code == 403
        for token in tokens:
            token.refresh_from_db()
            assert token.revoked_at is None

    @pytest.mark.parametrize("method", ["get", "post"])
    def test_another_persons_connection_is_not_found(
        self, signed_in_client, method
    ) -> None:
        other = ClientFactory()
        tokens = issue(approve(UserFactory(), other))
        path = reverse("account_assistant_disconnect", args=[other.pk])

        response = getattr(signed_in_client, method)(path)

        assert response.status_code == 404
        for token in tokens:
            token.refresh_from_db()
            assert token.revoked_at is None

    @pytest.mark.parametrize("method", ["get", "post"])
    def test_an_unknown_connection_is_not_found(self, signed_in_client, method) -> None:
        path = reverse("account_assistant_disconnect", args=[9999])

        assert getattr(signed_in_client, method)(path).status_code == 404


class TestAssistantViewHowToConnect:
    def section(self, response):
        soup = BeautifulSoup(response.content, "html.parser")
        return soup.select_one("[data-how-to-connect]")

    def test_the_section_shows_the_address_with_a_copy_button(
        self, signed_in_client
    ) -> None:
        response = signed_in_client.get(reverse("account_assistant"))

        section = self.section(response)
        field = section.select_one("[data-server-url]")
        assert field["value"] == "http://testserver/mcp"
        assert section.select("button[type=button]")

    def test_the_address_field_is_labelled_with_the_servers_title(
        self, signed_in_client
    ) -> None:
        response = signed_in_client.get(reverse("account_assistant"))

        section = self.section(response)
        field = section.select_one("[data-server-url]")
        label = section.select_one(f"label[for={field['id']}]")
        assert response.context["server_title"] in label.get_text()

    def test_the_command_line_instructions_add_the_address(
        self, signed_in_client
    ) -> None:
        response = signed_in_client.get(reverse("account_assistant"))

        command = self.section(response).select_one("[data-clients] code")
        assert "mcp add" in command.get_text()
        assert response.context["server_url"] in command.get_text()

    def test_a_different_url_name_through_the_setting_gives_its_address(
        self, signed_in_client, settings
    ) -> None:
        settings.MVP_ACCOUNTS_MCP_ENDPOINT = "overview"

        response = signed_in_client.get(reverse("account_assistant"))

        field = self.section(response).select_one("[data-server-url]")
        assert field["value"] == f"http://testserver{reverse('overview')}"

    def test_with_no_url_the_section_is_absent_and_the_page_renders(
        self, signed_in_client, settings
    ) -> None:
        settings.MVP_ACCOUNTS_MCP_ENDPOINT = "no-such-server"

        response = signed_in_client.get(reverse("account_assistant"))

        assert response.status_code == 200
        assert self.section(response) is None
        assert b"data-connections" in response.content


class TestAssistantViewTools:
    def card(self, response):
        soup = BeautifulSoup(response.content, "html.parser")
        return soup.select_one("[data-what-it-can-do]")

    def test_each_tool_is_listed_marked_by_whether_it_changes(
        self, signed_in_client
    ) -> None:
        response = signed_in_client.get(reverse("account_assistant"))

        rows = self.card(response).select("[data-tool]")
        assert [bool(row.select("[data-tool-changes]")) for row in rows] == [
            False,
            True,
        ]
        assert [bool(row.select("[data-tool-reads]")) for row in rows] == [True, False]

    def test_a_tool_the_person_lacks_permission_for_is_not_listed(
        self, signed_in_client, monkeypatch, settings
    ) -> None:
        settings.ALLOWED_HOSTS = ["testserver"]
        monkeypatch.setattr(servers, "resolve_mcp_server", lambda path: build_server())

        response = signed_in_client.get(reverse("account_assistant"))

        assert len(self.card(response).select("[data-tool]")) == 2

    def test_with_no_tools_the_card_is_absent_and_the_page_renders(
        self, signed_in_client, monkeypatch
    ) -> None:
        monkeypatch.setattr(servers, "resolve_mcp_server", lambda path: None)

        response = signed_in_client.get(reverse("account_assistant"))

        assert response.status_code == 200
        assert self.card(response) is None
        assert b"data-connections" in response.content
