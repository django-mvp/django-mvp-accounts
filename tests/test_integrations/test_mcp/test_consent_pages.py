"""The consent and error pages, through django-mcpz's own authorize view.

The subject is the templates under ``templates/django_mcpz/oauth/``, which a
view of django-mcpz renders, so the module mirrors no source file.
"""

from urllib.parse import urlencode

import pytest
from bs4 import BeautifulSoup
from django.http import HttpResponse
from django.template import engines
from django.template.loader import render_to_string
from django.urls import reverse
from django_mcpz.oauth.models import AuthorizationCode

from mvp_accounts.integrations.mcp import servers
from tests.factories import ClientFactory, build_server

CHALLENGE = "a" * 43


@pytest.fixture
def local_client(db):
    return ClientFactory(redirect_uris=["http://127.0.0.1:8123/callback"])


@pytest.fixture
def authorize_url():
    def build(client, **changes) -> str:
        params = {
            "client_id": client.client_id,
            "redirect_uri": client.redirect_uris[0],
            "response_type": "code",
            "code_challenge": CHALLENGE,
            "code_challenge_method": "S256",
            "resource": "http://testserver/mcp",
            "state": "xyz",
        }
        params.update(changes)
        return f"{reverse('django_mcpz_oauth:authorize')}?{urlencode(params)}"

    return build


def parse(response) -> BeautifulSoup:
    return BeautifulSoup(response.content, "html.parser")


class TestConsentPage:
    @pytest.mark.parametrize(
        ("fixture", "source"),
        [
            ("published_client", "published"),
            ("local_client", "local"),
            ("registered_client", "self_registered"),
        ],
    )
    def test_each_kind_of_client_is_marked_with_its_kind(
        self, request, signed_in_client, authorize_url, fixture, source
    ) -> None:
        client = request.getfixturevalue(fixture)

        response = signed_in_client.get(authorize_url(client))

        assert response.status_code == 200
        marks = parse(response).select("[data-client] [data-source]")
        assert [mark["data-source"] for mark in marks] == [source]

    def test_a_published_client_shows_the_host_that_publishes_it(
        self, signed_in_client, authorize_url, published_client
    ) -> None:
        response = signed_in_client.get(authorize_url(published_client))

        badge = parse(response).select_one("[data-source=published]")
        assert "assistant.example.com" in badge.get_text()

    def test_the_host_the_browser_goes_back_to_is_shown_for_a_remote_client(
        self, signed_in_client, authorize_url, registered_client
    ) -> None:
        response = signed_in_client.get(authorize_url(registered_client))

        line = parse(response).select_one("[data-redirect-host]")
        assert "other.example.org" in line.get_text()

    @pytest.mark.parametrize("fixture", ["published_client", "registered_client"])
    def test_the_warning_is_present_for_a_client_that_is_not_local(
        self, request, signed_in_client, authorize_url, fixture
    ) -> None:
        client = request.getfixturevalue(fixture)

        response = signed_in_client.get(authorize_url(client))

        assert parse(response).select("[role=alert]")

    def test_the_warning_is_absent_for_a_local_client(
        self, signed_in_client, authorize_url, local_client
    ) -> None:
        response = signed_in_client.get(authorize_url(local_client))

        assert not parse(response).select("[role=alert]")

    def test_the_requested_scope_is_shown_when_one_is_sent(
        self, signed_in_client, authorize_url, published_client
    ) -> None:
        response = signed_in_client.get(
            authorize_url(published_client, scope="notes:read")
        )

        assert parse(response).select_one("[data-scope]").get_text(strip=True) == (
            "notes:read"
        )

    def test_no_scope_is_shown_when_none_is_sent(
        self, signed_in_client, authorize_url, published_client
    ) -> None:
        response = signed_in_client.get(authorize_url(published_client))

        assert not parse(response).select("[data-scope]")

    def test_signing_out_returns_to_the_same_request(
        self, signed_in_client, authorize_url, published_client
    ) -> None:
        url = authorize_url(published_client)
        page = parse(signed_in_client.get(url))

        form = page.select_one("form[data-sign-out]")
        assert form["action"] == reverse("account_logout")
        assert form["method"] == "post"
        assert form.select_one("[name=next]")["value"] == url
        button = page.select_one(f"button[form={form['id']}]")
        assert button is not None

        response = signed_in_client.post(
            form["action"], {"next": form.select_one("[name=next]")["value"]}
        )

        assert response["Location"] == url
        assert signed_in_client.get(url).status_code == 302

    def test_the_page_has_a_form_with_allow_and_deny(
        self, signed_in_client, authorize_url, published_client
    ) -> None:
        response = signed_in_client.get(authorize_url(published_client))

        form = parse(response).select_one("form[data-consent-form]")
        assert form["method"] == "post"
        assert form.select_one("[name=csrfmiddlewaretoken]")
        values = {button["value"] for button in form.select("button[name=decision]")}
        assert values == {"allow", "deny"}

    def test_a_project_supplied_access_block_is_inside_the_form(
        self, signed_in_client, rf, published_client
    ) -> None:
        request = rf.get("/")
        request.user = signed_in_client.user
        template = engines["django"].from_string(
            '{% extends "django_mcpz/oauth/authorize.html" %}'
            '{% block consent.access %}<input name="level">{% endblock %}'
        )
        context = {
            "client": published_client,
            "redirect_host": "assistant.example.com",
            "redirect_is_local": False,
            "server_title": "Server",
            "resource": "http://testserver/mcp",
        }

        html = template.render(context, request=request)

        form = BeautifulSoup(html, "html.parser").select_one("[data-consent-form]")
        assert form.select_one("[name=level]")

    def test_allowing_is_handled_by_django_mcpz(
        self, signed_in_client, authorize_url, published_client
    ) -> None:
        response = signed_in_client.post(
            authorize_url(published_client), {"decision": "allow"}
        )

        assert response.status_code == 302
        assert "code=" in response["Location"]
        assert AuthorizationCode.objects.filter(client=published_client).count() == 1

    def test_denying_is_handled_by_django_mcpz(
        self, signed_in_client, authorize_url, published_client
    ) -> None:
        response = signed_in_client.post(
            authorize_url(published_client), {"decision": "deny"}
        )

        assert response.status_code == 302
        assert "error=access_denied" in response["Location"]
        assert not AuthorizationCode.objects.exists()

    def test_someone_not_signed_in_is_sent_to_sign_in_first(
        self, client, db, authorize_url, published_client
    ) -> None:
        response = client.get(authorize_url(published_client))

        assert response.status_code == 302
        assert response["Location"].startswith(reverse("account_login"))


class TestConsentPageTools:
    def block(self, response):
        return parse(response).select_one("[data-consent-tools]")

    def test_each_tool_is_listed_marked_by_whether_it_changes(
        self, signed_in_client, authorize_url, published_client
    ) -> None:
        response = signed_in_client.get(authorize_url(published_client))

        rows = self.block(response).select("[data-tool]")
        assert [bool(row.select("[data-tool-changes]")) for row in rows] == [
            False,
            True,
        ]
        assert [bool(row.select("[data-tool-reads]")) for row in rows] == [True, False]

    def test_a_tool_the_person_lacks_permission_for_is_not_listed(
        self, signed_in_client, authorize_url, published_client, monkeypatch
    ) -> None:
        monkeypatch.setattr(servers, "resolve_mcp_server", lambda path: build_server())

        response = signed_in_client.get(authorize_url(published_client))

        assert len(self.block(response).select("[data-tool]")) == 2

    def test_a_restricted_server_named_as_the_resource_shows_no_tools(
        self, signed_in_client, authorize_url, published_client, monkeypatch
    ) -> None:
        restricted = build_server()
        restricted.auth = lambda request: HttpResponse(status=403)
        monkeypatch.setattr(servers, "resolve_mcp_server", lambda path: restricted)

        response = signed_in_client.get(authorize_url(published_client))

        assert self.block(response) is None
        assert parse(response).select_one("form[data-consent-form]")

    def test_with_no_server_the_block_is_absent_and_the_form_remains(
        self, signed_in_client, authorize_url, published_client, monkeypatch
    ) -> None:
        monkeypatch.setattr(servers, "resolve_mcp_server", lambda path: None)

        response = signed_in_client.get(authorize_url(published_client))

        assert response.status_code == 200
        assert self.block(response) is None
        assert parse(response).select_one("form[data-consent-form]")


class TestErrorPage:
    def test_an_unknown_client_gets_a_bad_request(
        self, signed_in_client, published_client, authorize_url
    ) -> None:
        url = authorize_url(published_client, client_id="no-such-client")

        response = signed_in_client.get(url)

        assert response.status_code == 400

    def test_it_links_to_the_ai_assistant_page(
        self, signed_in_client, published_client, authorize_url
    ) -> None:
        url = authorize_url(published_client, client_id="no-such-client")

        response = signed_in_client.get(url)

        links = parse(response).select("a")
        assert reverse("account_assistant") in [link.get("href") for link in links]

    def test_it_shows_the_error_code_and_description_it_was_given(
        self, signed_in_client, rf
    ) -> None:
        request = rf.get("/")
        request.user = signed_in_client.user

        html = render_to_string(
            "django_mcpz/oauth/error.html",
            {"error": "invalid_client", "description": "Nothing matches that."},
            request=request,
        )

        details = BeautifulSoup(html, "html.parser").select_one("[data-error-details]")
        assert "invalid_client" in details.get_text()
        assert "Nothing matches that." in details.get_text()

    def test_a_long_description_is_cut_short(self, signed_in_client, rf) -> None:
        request = rf.get("/")
        request.user = signed_in_client.user

        html = render_to_string(
            "django_mcpz/oauth/error.html",
            {"error": "invalid_request", "description": "x" * 500},
            request=request,
        )

        details = BeautifulSoup(html, "html.parser").select_one("[data-error-details]")
        assert "x" * 201 not in details.get_text()
        assert "x" * 150 in details.get_text()
