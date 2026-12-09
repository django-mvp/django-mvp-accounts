"""A project extends a connection row, the consent page or the Integrations section.

The subject is the documented extension points seen from a project, with its own
templates in ``tests/templates_mcp_override``, so the module mirrors no source file.
"""

import copy
from pathlib import Path
from urllib.parse import urlencode

import pytest
from bs4 import BeautifulSoup
from django.urls import resolve, reverse
from django_mcpz.oauth.models import AuthorizationCode
from mvp.menus import AccountCenterMenu

from mvp_accounts.integrations.mcp.connections import Connection
from mvp_accounts.menus import AccountEntry
from tests.factories import ClientFactory, UserFactory
from tests.test_integrations.test_mcp.test_connections import approve, issue
from tests.test_integrations.test_mcp.test_docs import readme_example
from tests.test_integrations.test_mcp.test_menus import entry_of

OVERRIDES = Path(__file__).parents[2] / "templates_mcp_override"
CHALLENGE = "a" * 43


@pytest.fixture
def project_templates(settings):
    """Make the test project's own templates the first Django looks in."""
    templates = copy.deepcopy(settings.TEMPLATES)
    templates[0]["DIRS"] = [OVERRIDES, *templates[0]["DIRS"]]
    settings.TEMPLATES = templates


def soup(response) -> BeautifulSoup:
    return BeautifulSoup(response.content, "html.parser")


class TestProjectRow:
    @pytest.fixture
    def rows(self, signed_in_client, project_templates):
        for client in (ClientFactory(), ClientFactory()):
            issue(approve(signed_in_client.user, client))
        response = signed_in_client.get(reverse("account_assistant"))
        return soup(response).select("[data-connection]")

    @pytest.mark.parametrize("hook", ["badge", "detail", "action", "extra"])
    def test_each_block_is_filled_on_every_row(self, rows, hook) -> None:
        assert len(rows) == 2
        assert all(row.select(f"[data-project-{hook}]") for row in rows)

    def test_disconnect_is_still_on_every_row(self, rows) -> None:
        for row in rows:
            [link] = row.select("[data-disconnect]")
            assert link["href"].endswith("/disconnect/")

    def test_the_actions_block_comes_before_disconnect(self, rows) -> None:
        for row in rows:
            marks = row.select("[data-project-action], [data-disconnect]")
            assert [bool(m.has_attr("data-disconnect")) for m in marks] == [
                False,
                True,
            ]


class TestProjectAssistantPage:
    def test_the_projects_section_is_on_the_page(
        self, signed_in_client, project_templates
    ) -> None:
        response = signed_in_client.get(reverse("account_assistant"))

        assert soup(response).select("[data-project-section]")


class TestProjectConsentPage:
    @pytest.fixture
    def authorize_path(self, published_client):
        params = {
            "client_id": published_client.client_id,
            "redirect_uri": published_client.redirect_uris[0],
            "response_type": "code",
            "code_challenge": CHALLENGE,
            "code_challenge_method": "S256",
            "resource": "http://testserver/mcp",
            "state": "xyz",
        }
        return f"{reverse('django_mcpz_oauth:authorize')}?{urlencode(params)}"

    def test_the_projects_content_is_inside_the_form(
        self, signed_in_client, project_templates, authorize_path
    ) -> None:
        response = signed_in_client.get(authorize_path)

        form = soup(response).select_one("form[data-consent-form]")
        assert form.select_one("[name=level][data-project-access]")

    def test_the_projects_field_is_posted_with_the_decision(
        self, signed_in_client, project_templates, authorize_path, published_client
    ) -> None:
        response = signed_in_client.post(
            authorize_path, {"decision": "allow", "level": "write"}
        )

        assert response.status_code == 302
        assert "code=" in response["Location"]
        assert AuthorizationCode.objects.filter(client=published_client).count() == 1


class TestProjectSection:
    def test_a_project_entry_sits_with_the_assistant_entry(
        self, rf, db, monkeypatch
    ) -> None:
        monkeypatch.setattr(AccountCenterMenu, "children", AccountCenterMenu.children)
        entry = AccountEntry(
            name="project_page",
            view_name="account_assistant",
            extra_context={"label": "Project page", "icon": "assistant"},
        )
        AccountCenterMenu.append(entry, section="integrations")
        path = reverse("account-center")
        request = rf.get(path)
        request.user = UserFactory()
        request.resolver_match = resolve(path)

        menu = AccountCenterMenu.process(request)

        ours = entry_of(menu, "project_page")[1]
        theirs = entry_of(menu, "assistant_connections")[1]
        assert ours.name == theirs.name == "section-integrations"


class TestReadmeComponentExample:
    def test_the_documented_slots_draw_in_the_row_beside_disconnect(
        self, render, db, published_client
    ) -> None:
        person = UserFactory()
        issue(approve(person, published_client))
        connection = Connection.for_user(person)[0]

        html = render(
            readme_example("Use the connection row on your own page"),
            connection=connection,
        )

        row = BeautifulSoup(html, "html.parser").select_one("[data-connection]")
        for hook in ("badge", "detail", "action", "extra"):
            assert row.select(f"[data-project-{hook}]"), hook
        assert row.select("[data-disconnect]")
