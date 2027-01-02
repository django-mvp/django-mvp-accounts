"""The ``mvp_accounts.organizations.switcher`` and ``switcher_rows`` components.

Neither has a Python module. They are found by their data attributes, the
forms they post and their links.
"""

import pytest
from bs4 import BeautifulSoup
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory
from django.urls import reverse

from mvp_accounts.organizations.current import CurrentOrganization
from tests.factories import OrganizationFactory, UserFactory

BAR = "<c-mvp_accounts.organizations.switcher />"
ROWS = "<c-mvp_accounts.organizations.switcher_rows />"
BOTH = f"<ul>{ROWS}</ul>{BAR}"
PATH = "/account/tokens/?page=2"


def render_for(render, source, user, chosen=None):
    request = RequestFactory().get(PATH)
    request.user = user
    request.session = (
        {} if chosen is None else {CurrentOrganization.session_key: chosen.pk}
    )
    html = render(source, request=request, csrf_token="token-value")
    return BeautifulSoup(html, "html.parser")


def switch_targets(page) -> dict[str, object]:
    """The organisations a person can switch to, by primary key, with their form."""
    targets = {}
    for button in page.select("button[data-organization-switch]"):
        targets[button["data-organization-switch"]] = page.find(
            "form", id=button["form"]
        )
    return targets


@pytest.fixture
def person(db):
    return UserFactory()


@pytest.fixture
def alpha(person):
    return OrganizationFactory(name="Alpha", owner=person)


@pytest.fixture
def beta(person):
    organization = OrganizationFactory(name="Beta", owner=UserFactory())
    organization.add_user(person)
    return organization


@pytest.mark.parametrize("source", [BAR, ROWS])
class TestSwitcherComponents:
    def test_the_current_organisation_is_marked_and_not_offered_as_a_switch(
        self, render, person, beta, alpha, source
    ) -> None:
        page = render_for(render, source, person, chosen=beta)

        current = page.select("[data-current-organization]")
        assert [tag["data-current-organization"] for tag in current] == [str(beta.pk)]
        assert set(switch_targets(page)) == {str(alpha.pk)}

    def test_the_first_by_name_is_current_before_any_switch(
        self, render, person, beta, alpha, source
    ) -> None:
        page = render_for(render, source, person)

        current = page.select("[data-current-organization]")
        assert [tag["data-current-organization"] for tag in current] == [str(alpha.pk)]

    def test_each_other_organisation_is_a_form_posting_to_the_switch_view(
        self, render, person, beta, alpha, source
    ) -> None:
        page = render_for(render, source, person)

        form = switch_targets(page)[str(beta.pk)]
        assert form["method"] == "post"
        assert form["action"] == reverse("account_organization_switch")
        assert form.select_one("input[name=next]")["value"] == PATH
        token = form.select_one("input[name=csrfmiddlewaretoken]")
        assert token["value"] == "token-value"
        button = page.select_one(f'button[data-organization-switch="{beta.pk}"]')
        assert button["name"] == "organization"
        assert button["value"] == str(beta.pk)
        assert button["type"] == "submit"

    def test_it_links_to_the_organisations_page(
        self, render, person, alpha, source
    ) -> None:
        page = render_for(render, source, person)

        hrefs = [link["href"] for link in page.find_all("a", href=True)]
        assert reverse("account_organizations") in hrefs

    def test_a_name_with_markup_is_escaped(self, render, person, source) -> None:
        OrganizationFactory(name='"><b id="injected">', owner=person)

        page = render_for(render, source, person)

        assert page.find(id="injected") is None

    def test_a_person_in_none_gets_nothing(self, render, person, source) -> None:
        page = render_for(render, source, person)

        assert page.get_text(strip=True) == ""
        assert page.find(True) is None

    def test_a_visitor_gets_nothing(self, render, db, alpha, source) -> None:
        page = render_for(render, source, AnonymousUser())

        assert page.find(True) is None

    def test_a_project_that_has_not_routed_the_switch_gets_nothing(
        self, render, settings, person, beta, alpha, source
    ) -> None:
        settings.ROOT_URLCONF = "tests.urls_without_organizations"

        page = render_for(render, source, person)

        assert page.find(True) is None


class TestSwitcherBar:
    def test_the_button_names_the_organisation_the_person_works_in(
        self, render, person, beta, alpha
    ) -> None:
        page = render_for(render, BAR, person, chosen=beta)

        button = page.select_one("[data-organization-switcher] [role=button]")
        assert button.get_text(strip=True) == beta.name


class TestPlacedTogether:
    def test_both_on_one_page_post_through_forms_of_their_own(
        self, render, person, beta, alpha
    ) -> None:
        page = render_for(render, BOTH, person)

        ids = [form["id"] for form in page.find_all("form")]
        assert len(ids) == 2
        assert len(set(ids)) == 2
        assert {button["form"] for button in page.select("button[form]")} == set(ids)
