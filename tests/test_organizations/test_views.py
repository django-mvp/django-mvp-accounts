"""The mirror of ``mvp_accounts/organizations/views.py``: one class per page."""

import textwrap

import pytest
from bs4 import BeautifulSoup
from django.contrib import messages
from django.contrib.messages import get_messages
from django.db import connection
from django.shortcuts import resolve_url
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from organizations.models import Organization

from tests.factories import OrganizationFactory, UserFactory

LIST_URL = "/account/organizations/"


def rows_of(response) -> dict[str, dict[str, str]]:
    """The organisations the page lists, by primary key, with their role and members."""
    page = BeautifulSoup(response.content.decode(), "html.parser")
    return {
        row["data-organization"]: {
            "role": row["data-role"],
            "members": row["data-members"],
        }
        for row in page.select("[data-organization]")
    }


def names_in_order(response) -> list[str]:
    """The listed organisations' primary keys, in the order the page draws them."""
    page = BeautifulSoup(response.content.decode(), "html.parser")
    return [row["data-organization"] for row in page.select("[data-organization]")]


class TestOrganizationsView:
    def test_a_visitor_is_sent_to_sign_in(self, client, db) -> None:
        response = client.get(reverse("account_organizations"))

        assert response.status_code == 302
        assert response["Location"] == (
            f"{resolve_url('account_login')}?next={LIST_URL}"
        )

    def test_it_lists_the_organisations_the_person_belongs_to_and_no_others(
        self, signed_in_client
    ) -> None:
        mine = OrganizationFactory(owner=signed_in_client.user)
        other = OrganizationFactory()

        rows = rows_of(signed_in_client.get(reverse("account_organizations")))

        assert set(rows) == {str(mine.pk)}
        assert str(other.pk) not in rows

    def test_an_inactive_organisation_is_not_listed(self, signed_in_client) -> None:
        OrganizationFactory(owner=signed_in_client.user, is_active=False)

        response = signed_in_client.get(reverse("account_organizations"))

        assert rows_of(response) == {}

    def test_each_row_has_the_persons_role_and_the_member_count(
        self, signed_in_client
    ) -> None:
        person = signed_in_client.user
        owned = OrganizationFactory(owner=person)
        owned.add_user(UserFactory())
        administered = OrganizationFactory()
        administered.add_user(person, is_admin=True)
        joined = OrganizationFactory()
        joined.add_user(UserFactory())
        joined.add_user(UserFactory())
        joined.add_user(person)

        rows = rows_of(signed_in_client.get(reverse("account_organizations")))

        assert rows == {
            str(owned.pk): {"role": "owner", "members": "2"},
            str(administered.pk): {"role": "admin", "members": "2"},
            str(joined.pk): {"role": "member", "members": "4"},
        }

    def test_the_rows_are_ordered_by_name(self, signed_in_client) -> None:
        second = OrganizationFactory(name="Beta", owner=signed_in_client.user)
        first = OrganizationFactory(name="Alpha", owner=signed_in_client.user)

        response = signed_in_client.get(reverse("account_organizations"))

        assert names_in_order(response) == [str(first.pk), str(second.pk)]

    def test_a_person_in_none_gets_the_empty_state_and_no_rows(
        self, signed_in_client
    ) -> None:
        OrganizationFactory()

        response = signed_in_client.get(reverse("account_organizations"))

        page = BeautifulSoup(response.content.decode(), "html.parser")
        assert page.select("[data-organizations-empty]")
        assert rows_of(response) == {}

    def test_a_person_the_project_does_not_let_create_still_sees_their_own(
        self, signed_in_client, settings
    ) -> None:
        settings.MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS = "tests.access.staff_only"
        mine = OrganizationFactory(owner=signed_in_client.user)

        response = signed_in_client.get(reverse("account_organizations"))

        assert response.status_code == 200
        assert set(rows_of(response)) == {str(mine.pk)}

    def test_the_page_costs_the_same_queries_for_one_organisation_and_several(
        self, signed_in_client, django_assert_num_queries
    ) -> None:
        OrganizationFactory(owner=signed_in_client.user)
        signed_in_client.get(LIST_URL)  # the first request also records the session
        with CaptureQueriesContext(connection) as one:
            signed_in_client.get(LIST_URL)
        for _ in range(3):
            organization = OrganizationFactory(owner=signed_in_client.user)
            organization.add_user(UserFactory())

        with django_assert_num_queries(len(one)):
            signed_in_client.get(LIST_URL)


WITHOUT_ALLAUTH = textwrap.dedent(
    """
    import json

    import django

    django.setup()

    from django.contrib.auth import get_user_model
    from django.core.management import call_command
    from django.test import Client
    from django.urls import reverse

    call_command("migrate", verbosity=0)
    user = get_user_model().objects.create_user("person", password="password")
    client = Client()
    client.force_login(user)

    account_center = client.get(reverse("account-center"))
    organizations = client.get(reverse("account_organizations"))

    print(json.dumps({
        "url": reverse("account_organizations"),
        "account_center": [account_center.status_code, account_center.content.decode()],
        "organizations": organizations.status_code,
    }))
    """
)


@pytest.fixture(scope="module")
def without_allauth(run_in_subprocess) -> dict:
    return run_in_subprocess("tests.settings_without_allauth", WITHOUT_ALLAUTH)


@pytest.mark.slow
class TestOrganizationsWithoutAllauth:
    def test_the_page_answers_a_signed_in_person(self, without_allauth) -> None:
        assert without_allauth["organizations"] == 200

    def test_the_account_center_has_the_entry_and_the_card(
        self, without_allauth
    ) -> None:
        result = without_allauth
        status, page = result["account_center"]
        cards = BeautifulSoup(page, "html.parser").find(id="account-center-cards")
        assert status == 200
        assert f'href="{result["url"]}"' in page
        assert cards.select(f'a[href="{result["url"]}"]')


CREATE_URL = "/account/organizations/create/"


def hrefs_in(response) -> set[str]:
    """Every address a link on the page goes to."""
    page = BeautifulSoup(response.content.decode(), "html.parser")
    return {link["href"] for link in page.select("a[href]")}


class TestCreateOrganizationView:
    def test_a_visitor_is_sent_to_sign_in(self, client, db) -> None:
        response = client.get(reverse("account_organization_create"))

        assert response.status_code == 302
        assert response["Location"] == (
            f"{resolve_url('account_login')}?next={CREATE_URL}"
        )

    def test_the_form_is_shown_to_a_person_who_may_create(
        self, signed_in_client
    ) -> None:
        response = signed_in_client.get(reverse("account_organization_create"))

        assert response.status_code == 200
        assert list(response.context["form"].fields) == ["name"]

    def test_creating_makes_the_person_the_owner_and_lists_it(
        self, signed_in_client
    ) -> None:
        person = signed_in_client.user

        response = signed_in_client.post(
            reverse("account_organization_create"), {"name": "Greenfield"}
        )

        organization = Organization.objects.get(name="Greenfield")
        assert organization.is_owner(person)
        assert response.status_code == 302
        assert response["Location"] == reverse("account_organizations")
        listed = rows_of(signed_in_client.get(response["Location"]))
        assert listed == {str(organization.pk): {"role": "owner", "members": "1"}}

    def test_creating_adds_a_success_message(self, signed_in_client) -> None:
        response = signed_in_client.post(
            reverse("account_organization_create"), {"name": "Greenfield"}
        )

        levels = [message.level for message in get_messages(response.wsgi_request)]
        assert levels == [messages.SUCCESS]

    def test_a_refused_name_creates_nothing_and_shows_the_error_on_its_field(
        self, signed_in_client
    ) -> None:
        response = signed_in_client.post(
            reverse("account_organization_create"), {"name": " "}
        )

        assert response.status_code == 200
        assert response.context["form"].has_error("name", code="required")
        assert not Organization.objects.exists()

    def test_a_person_the_project_does_not_let_create_is_refused_on_get_and_post(
        self, signed_in_client, settings
    ) -> None:
        settings.MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS = "tests.access.staff_only"
        url = reverse("account_organization_create")

        got = signed_in_client.get(url)
        posted = signed_in_client.post(url, {"name": "Greenfield"})

        assert (got.status_code, posted.status_code) == (403, 403)
        assert not Organization.objects.exists()

    def test_a_person_the_project_lets_create_is_not_refused(
        self, signed_in_client, settings
    ) -> None:
        settings.MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS = "tests.access.staff_only"
        signed_in_client.user.is_staff = True
        signed_in_client.user.save()

        response = signed_in_client.get(reverse("account_organization_create"))

        assert response.status_code == 200

    def test_the_list_links_to_creating_for_a_person_who_may(
        self, signed_in_client
    ) -> None:
        response = signed_in_client.get(reverse("account_organizations"))

        assert reverse("account_organization_create") in hrefs_in(response)

    def test_the_list_offers_no_link_to_creating_to_a_person_who_may_not(
        self, signed_in_client, settings
    ) -> None:
        settings.MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS = "tests.access.staff_only"

        response = signed_in_client.get(reverse("account_organizations"))

        assert reverse("account_organization_create") not in hrefs_in(response)
