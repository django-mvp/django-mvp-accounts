"""The mirror of ``mvp_accounts/organizations/views.py``: one class per page."""

import re
import textwrap
import uuid
from urllib.parse import parse_qs, urlsplit

import pytest
from bs4 import BeautifulSoup
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.db import connection
from django.shortcuts import resolve_url
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from django.urls import get_resolver, reverse
from organizations.models import (
    Organization,
    OrganizationInvitation,
    OrganizationOwner,
    OrganizationUser,
)

from mvp_accounts.organizations import urls
from mvp_accounts.organizations.current import (
    CurrentOrganization,
    get_current_organization,
)
from mvp_accounts.organizations.views import LeaveOrganizationView
from tests.factories import (
    EmailAddressFactory,
    InvitationFactory,
    OrganizationFactory,
    UserFactory,
)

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

    def test_each_row_states_how_many_members_it_has(self, signed_in_client) -> None:
        for size in (1, 2, 3):
            organization = OrganizationFactory(owner=signed_in_client.user)
            for _ in range(size - 1):
                organization.add_user(UserFactory())

        page = BeautifulSoup(
            signed_in_client.get(LIST_URL).content.decode(), "html.parser"
        )

        shown = [
            row.get_text(" ", strip=True).split()[-2]
            for row in page.select("[data-organization]")
        ]
        assert sorted(shown) == ["1", "2", "3"]

    def test_a_role_reads_the_same_on_the_list_as_on_the_organisations_own_page(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.member)
        own_page = BeautifulSoup(
            client.get(
                reverse("account_organization", args=[roles.organization.pk])
            ).content.decode(),
            "html.parser",
        )
        label_of = {
            role: own_page.select_one(f'[data-member="{person.pk}"]')
            .get_text("\n", strip=True)
            .splitlines()[-1]
            for role, person in (
                ("owner", roles.owner),
                ("admin", roles.admin),
                ("member", roles.member),
            )
        }
        person = UserFactory()
        OrganizationFactory(owner=person)
        OrganizationFactory().add_user(person, is_admin=True)
        OrganizationFactory().add_user(person)
        client.force_login(person)

        listed = BeautifulSoup(client.get(LIST_URL).content.decode(), "html.parser")

        assert len(set(label_of.values())) == 3
        assert {
            row["data-role"]: row.get_text("\n", strip=True).splitlines()[1]
            for row in listed.select("[data-organization]")
        } == label_of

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


def pending_invitations(organization) -> list:
    """The organisation's invitations nobody has accepted."""
    return list(
        OrganizationInvitation.objects.filter(
            organization=organization, invitee__isnull=True
        ).order_by("pk")
    )


def response_has_link(response, href: str) -> bool:
    """Say whether a link on the page goes to ``href``."""
    return href in hrefs_in(response)


def hrefs_in(response) -> set[str]:
    """Every address a link on the page goes to."""
    page = BeautifulSoup(response.content.decode(), "html.parser")
    return {link["href"] for link in page.select("a[href]")}


def main_of(response) -> BeautifulSoup:
    """The page's own content, without the navigation the layout draws."""
    return BeautifulSoup(response.content.decode(), "html.parser").select_one("main")


def main_links(response) -> list[str]:
    """Where the links in the page's own content go, in the order they are drawn."""
    return [link["href"] for link in main_of(response).select("a[href]")]


def main_form_actions(response) -> list[str]:
    """Where the forms in the page's own content post to."""
    return [form["action"] for form in main_of(response).select("form[method=post]")]


class TestCreateOrganizationView:
    def test_a_visitor_is_sent_to_sign_in(self, client, db) -> None:
        response = client.get(reverse("account_organization_create"))

        assert response.status_code == 302
        assert response["Location"] == (
            f"{resolve_url('account_login')}?next={CREATE_URL}"
        )

    def test_the_form_posts_back_to_this_page_and_cancel_returns_to_the_list(
        self, signed_in_client
    ) -> None:
        response = signed_in_client.get(CREATE_URL)

        assert main_form_actions(response) == [CREATE_URL]
        assert main_links(response) == [reverse("account_organizations")]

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


def members_of(response) -> list[dict[str, str | bool]]:
    """The members the page lists, in the order it draws them."""
    page = BeautifulSoup(response.content.decode(), "html.parser")
    return [
        {
            "user": row["data-member"],
            "role": row["data-role"],
            "you": row["data-you"] == "true",
        }
        for row in page.select("[data-member]")
    ]


def invitations_of(response) -> list[str]:
    """The primary keys of the pending invitations the page lists."""
    page = BeautifulSoup(response.content.decode(), "html.parser")
    return [row["data-invitation"] for row in page.select("[data-invitation]")]


def has_invitations_card(response) -> bool:
    page = BeautifulSoup(response.content.decode(), "html.parser")
    return bool(page.select("[data-invitations]"))


class TestOrganizationView:
    def test_a_visitor_is_sent_to_sign_in(self, client, organization_roles) -> None:
        url = reverse("account_organization", args=[organization_roles.organization.pk])

        response = client.get(url)

        assert response.status_code == 302
        assert response["Location"] == f"{resolve_url('account_login')}?next={url}"

    def test_only_its_own_members_and_invitations_are_listed(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        elsewhere = OrganizationFactory()
        elsewhere.add_user(UserFactory())
        InvitationFactory(organization=elsewhere)
        own = InvitationFactory(organization=roles.organization)
        client.force_login(roles.admin)

        response = client.get(
            reverse("account_organization", args=[roles.organization.pk])
        )

        assert {row["user"] for row in members_of(response)} == {
            str(person.pk) for person in (roles.owner, roles.admin, roles.member)
        }
        assert invitations_of(response) == [str(own.pk)]

    def test_a_member_with_a_name_is_shown_with_their_address_too(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        roles.admin.first_name, roles.admin.last_name = "Ada", "Lovelace"
        roles.admin.save()
        nameless = UserFactory(
            username="nameless@example.com", email="nameless@example.com"
        )
        roles.organization.add_user(nameless)
        client.force_login(roles.member)

        response = client.get(
            reverse("account_organization", args=[roles.organization.pk])
        )

        page = BeautifulSoup(response.content.decode(), "html.parser")

        def row_text(person) -> str:
            row = page.select_one(f'[data-member="{person.pk}"]')
            return " ".join(row.get_text(" ", strip=True).split())

        assert row_text(roles.admin).count(roles.admin.email) == 1
        assert row_text(nameless).count(nameless.email) == 1

    def test_a_member_sees_every_member_with_their_role_and_no_invitations(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        InvitationFactory(organization=roles.organization)
        client.force_login(roles.member)

        response = client.get(
            reverse("account_organization", args=[roles.organization.pk])
        )

        assert response.status_code == 200
        assert {row["user"]: row["role"] for row in members_of(response)} == {
            str(roles.owner.pk): "owner",
            str(roles.admin.pk): "admin",
            str(roles.member.pk): "member",
        }
        assert invitations_of(response) == []
        assert not has_invitations_card(response)

    @pytest.mark.parametrize("role", ["owner", "admin"])
    def test_an_owner_and_an_admin_see_the_pending_invitations(
        self, client, organization_roles, role
    ) -> None:
        roles = organization_roles
        pending = InvitationFactory(organization=roles.organization)
        accepted = InvitationFactory(
            organization=roles.organization, invitee=UserFactory()
        )
        client.force_login(getattr(roles, role))

        response = client.get(
            reverse("account_organization", args=[roles.organization.pk])
        )

        assert has_invitations_card(response)
        assert invitations_of(response) == [str(pending.pk)]
        assert str(accepted.pk) not in invitations_of(response)

    def test_the_invitations_card_is_left_out_when_nothing_is_pending(
        self, client, organization_roles
    ) -> None:
        client.force_login(organization_roles.owner)

        response = client.get(
            reverse("account_organization", args=[organization_roles.organization.pk])
        )

        assert not has_invitations_card(response)

    def test_the_owner_comes_first_then_admins_then_members_each_by_name(
        self, client, db
    ) -> None:
        owner = UserFactory(first_name="Zed")
        organization = OrganizationFactory(owner=owner)
        people = {
            "Bea": True,
            "Cat": False,
            "Amy": True,
            "Abe": False,
        }
        added = {name: UserFactory(first_name=name) for name in people}
        for name, is_admin in people.items():
            organization.add_user(added[name], is_admin=is_admin)
        nameless = UserFactory(username="a-nameless@example.com")
        organization.add_user(nameless)
        client.force_login(owner)

        response = client.get(reverse("account_organization", args=[organization.pk]))

        assert [row["user"] for row in members_of(response)] == [
            str(person.pk)
            for person in (
                owner,
                added["Amy"],
                added["Bea"],
                nameless,
                added["Abe"],
                added["Cat"],
            )
        ]

    def test_only_the_row_of_the_person_looking_is_marked(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.admin)

        response = client.get(
            reverse("account_organization", args=[roles.organization.pk])
        )

        assert [row["user"] for row in members_of(response) if row["you"]] == [
            str(roles.admin.pk)
        ]

    def test_a_person_who_is_not_a_member_gets_not_found_and_no_name(
        self, signed_in_client, organization_roles
    ) -> None:
        organization = organization_roles.organization

        response = signed_in_client.get(
            reverse("account_organization", args=[organization.pk])
        )

        assert response.status_code == 404
        assert organization.name not in response.content.decode()

    def test_a_superuser_who_is_not_a_member_gets_not_found(
        self, client, organization_roles
    ) -> None:
        client.force_login(UserFactory(is_superuser=True, is_staff=True))

        response = client.get(
            reverse("account_organization", args=[organization_roles.organization.pk])
        )

        assert response.status_code == 404

    def test_an_inactive_organisation_gets_not_found_for_its_members(
        self, client, organization_roles
    ) -> None:
        organization = organization_roles.organization
        organization.is_active = False
        organization.save()
        client.force_login(organization_roles.owner)

        response = client.get(reverse("account_organization", args=[organization.pk]))

        assert response.status_code == 404

    def test_an_organisation_whose_owner_account_was_deleted_still_opens(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        roles.owner.delete()
        client.force_login(roles.admin)

        response = client.get(
            reverse("account_organization", args=[roles.organization.pk])
        )

        assert response.status_code == 200
        assert {row["role"] for row in members_of(response)} == {"admin", "member"}

    def test_the_list_links_each_row_to_its_organisation(
        self, signed_in_client
    ) -> None:
        mine = OrganizationFactory(owner=signed_in_client.user)

        response = signed_in_client.get(reverse("account_organizations"))

        assert reverse("account_organization", args=[mine.pk]) in hrefs_in(response)

    def test_the_page_costs_the_same_queries_for_one_member_and_several(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        url = reverse("account_organization", args=[roles.organization.pk])
        client.force_login(roles.owner)
        InvitationFactory(organization=roles.organization)
        client.get(url)  # the first request also records the session
        with CaptureQueriesContext(connection) as one:
            client.get(url)
        for _ in range(3):
            roles.organization.add_user(UserFactory())
            InvitationFactory(organization=roles.organization)

        with CaptureQueriesContext(connection) as several:
            client.get(url)

        assert len(several) == len(one)


def organization_state(organization) -> list:
    """Every row that belongs to the organisation, to compare before and after."""
    return [
        list(Organization.objects.filter(pk=organization.pk).values()),
        list(OrganizationUser.objects.filter(organization=organization).values()),
        list(OrganizationOwner.objects.filter(organization=organization).values()),
        list(OrganizationInvitation.objects.filter(organization=organization).values()),
    ]


def sample_kwargs(route, organization) -> dict:
    """The arguments to reverse ``route``, with the organisation's own primary key."""
    kwargs = {"pk": organization.pk}
    for name in route.pattern.converters:
        kwargs.setdefault(name, 1)
    return kwargs


class TestEveryRouteOfAnOrganisationRefusesANonMember:
    @pytest.mark.parametrize("superuser", [False, True], ids=["person", "superuser"])
    def test_each_route_answers_not_found_and_changes_nothing(
        self, client, organization_roles, superuser
    ) -> None:
        organization = organization_roles.organization
        InvitationFactory(organization=organization)
        outsider = UserFactory(is_superuser=superuser, is_staff=superuser)
        client.force_login(outsider)
        before = organization_state(organization)
        failures = []
        checked = 0

        for route in urls.urlpatterns:
            if "pk" not in route.pattern.converters:
                continue
            checked += 1
            methods = set(route.callback.view_class.http_method_names) & {"get", "post"}
            path = reverse(route.name, kwargs=sample_kwargs(route, organization))
            for method in sorted(methods):
                response = getattr(client, method)(path)
                body = response.content.decode()
                if response.status_code != 404 or organization.name in body:
                    failures.append((route.name, method, response.status_code))

        assert checked > 0
        assert failures == []
        assert organization_state(organization) == before


class TestInviteView:
    def url_for(self, organization) -> str:
        return reverse("account_organization_invite", args=[organization.pk])

    def test_a_visitor_is_sent_to_sign_in(self, client, organization_roles) -> None:
        url = self.url_for(organization_roles.organization)

        response = client.get(url)

        assert response.status_code == 302
        assert response["Location"] == f"{resolve_url('account_login')}?next={url}"

    def test_the_form_posts_back_to_this_page_and_cancel_returns_to_the_organisation(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.admin)
        url = reverse("account_organization_invite", args=[roles.organization.pk])

        response = client.get(url)

        assert main_form_actions(response) == [url]
        assert main_links(response) == [
            reverse("account_organization", args=[roles.organization.pk])
        ]

    def test_a_member_who_is_not_an_admin_is_refused_on_get_and_post(
        self, client, organization_roles, mailoutbox, django_capture_on_commit_callbacks
    ) -> None:
        roles = organization_roles
        client.force_login(roles.member)
        url = self.url_for(roles.organization)

        with django_capture_on_commit_callbacks(execute=True):
            got = client.get(url)
            posted = client.post(url, {"address": "new@example.com"})

        assert (got.status_code, posted.status_code) == (403, 403)
        assert pending_invitations(roles.organization) == []
        assert mailoutbox == []

    @pytest.mark.parametrize("role", ["owner", "admin"])
    def test_an_owner_and_an_admin_are_shown_the_form(
        self, client, organization_roles, role
    ) -> None:
        client.force_login(getattr(organization_roles, role))

        response = client.get(self.url_for(organization_roles.organization))

        assert response.status_code == 200
        assert list(response.context["form"].fields) == ["address"]

    def test_inviting_keeps_a_pending_invitation_and_sends_the_email(
        self, client, organization_roles, mailoutbox, django_capture_on_commit_callbacks
    ) -> None:
        roles = organization_roles
        client.force_login(roles.admin)

        with django_capture_on_commit_callbacks(execute=True):
            response = client.post(
                self.url_for(roles.organization), {"address": "New@Example.com"}
            )

        [invitation] = pending_invitations(roles.organization)
        assert invitation.invitee_identifier == "new@example.com"
        assert response.status_code == 302
        assert response["Location"] == reverse(
            "account_organization", args=[roles.organization.pk]
        )
        assert [m.to for m in mailoutbox] == [["new@example.com"]]
        levels = [message.level for message in get_messages(response.wsgi_request)]
        assert levels == [messages.SUCCESS]
        page = client.get(response["Location"])
        assert invitations_of(page) == [str(invitation.pk)]

    def test_a_member_address_is_refused_on_its_field_and_nothing_is_sent(
        self, client, organization_roles, mailoutbox, django_capture_on_commit_callbacks
    ) -> None:
        roles = organization_roles
        client.force_login(roles.admin)

        with django_capture_on_commit_callbacks(execute=True):
            response = client.post(
                self.url_for(roles.organization), {"address": roles.member.email}
            )

        assert response.status_code == 200
        assert response.context["form"].has_error("address", code="already_member")
        assert pending_invitations(roles.organization) == []
        assert mailoutbox == []

    def test_an_address_a_member_has_not_confirmed_is_invited(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        EmailAddressFactory(
            user=roles.member,
            email="unconfirmed@example.com",
            primary=False,
            verified=False,
        )
        client.force_login(roles.admin)

        response = client.post(
            self.url_for(roles.organization), {"address": "unconfirmed@example.com"}
        )

        assert response.status_code == 302
        assert len(pending_invitations(roles.organization)) == 1

    def test_inviting_an_address_again_sends_its_email_again_on_the_same_invitation(
        self, client, organization_roles, mailoutbox, django_capture_on_commit_callbacks
    ) -> None:
        roles = organization_roles
        client.force_login(roles.admin)
        url = self.url_for(roles.organization)

        with django_capture_on_commit_callbacks(execute=True):
            client.post(url, {"address": "new@example.com"})
            client.post(url, {"address": "new@example.com"})

        assert len(pending_invitations(roles.organization)) == 1
        assert len(mailoutbox) == 2

    def test_the_page_links_to_inviting_for_an_admin_and_not_for_a_member(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        detail = reverse("account_organization", args=[roles.organization.pk])

        client.force_login(roles.admin)
        as_admin = hrefs_in(client.get(detail))
        client.force_login(roles.member)
        as_member = hrefs_in(client.get(detail))

        assert self.url_for(roles.organization) in as_admin
        assert self.url_for(roles.organization) not in as_member


class TestRemindView:
    def url_for(self, invitation) -> str:
        return reverse(
            "account_organization_remind",
            args=[invitation.organization_id, invitation.pk],
        )

    @pytest.mark.parametrize("role", ["owner", "admin"])
    def test_an_owner_and_an_admin_send_the_email_again_and_change_nothing(
        self,
        client,
        organization_roles,
        mailoutbox,
        django_capture_on_commit_callbacks,
        role,
    ) -> None:
        roles = organization_roles
        invitation = InvitationFactory(
            organization=roles.organization, invited_by=roles.owner
        )
        before = list(OrganizationInvitation.objects.values())
        client.force_login(getattr(roles, role))

        with django_capture_on_commit_callbacks(execute=True):
            response = client.post(self.url_for(invitation))

        [message] = mailoutbox
        assert message.to == [invitation.invitee_identifier]
        assert str(invitation.guid) in message.body
        assert list(OrganizationInvitation.objects.values()) == before
        assert response.status_code == 302
        assert response["Location"] == reverse(
            "account_organization", args=[roles.organization.pk]
        )
        levels = [message.level for message in get_messages(response.wsgi_request)]
        assert levels == [messages.SUCCESS]

    def test_a_member_who_is_not_an_admin_is_refused_and_nothing_is_sent(
        self, client, organization_roles, mailoutbox, django_capture_on_commit_callbacks
    ) -> None:
        roles = organization_roles
        invitation = InvitationFactory(organization=roles.organization)
        client.force_login(roles.member)

        with django_capture_on_commit_callbacks(execute=True):
            response = client.post(self.url_for(invitation))

        assert response.status_code == 403
        assert mailoutbox == []

    def test_a_visitor_is_sent_to_sign_in(self, client, organization_roles) -> None:
        invitation = InvitationFactory(organization=organization_roles.organization)

        response = client.post(self.url_for(invitation))

        assert response.status_code == 302
        assert response["Location"].startswith(resolve_url("account_login"))

    def test_only_a_post_is_answered(self, client, organization_roles) -> None:
        invitation = InvitationFactory(organization=organization_roles.organization)
        client.force_login(organization_roles.admin)

        response = client.get(self.url_for(invitation))

        assert response.status_code == 405

    def test_an_accepted_invitation_is_not_found_and_nothing_is_sent(
        self, client, organization_roles, mailoutbox, django_capture_on_commit_callbacks
    ) -> None:
        roles = organization_roles
        accepted = InvitationFactory(
            organization=roles.organization, invitee=UserFactory()
        )
        client.force_login(roles.admin)

        with django_capture_on_commit_callbacks(execute=True):
            response = client.post(self.url_for(accepted))

        assert response.status_code == 404
        assert mailoutbox == []

    def test_an_invitation_of_another_organisation_is_not_found(
        self, client, organization_roles, mailoutbox, django_capture_on_commit_callbacks
    ) -> None:
        roles = organization_roles
        elsewhere = InvitationFactory()
        client.force_login(roles.admin)
        url = reverse(
            "account_organization_remind", args=[roles.organization.pk, elsewhere.pk]
        )

        with django_capture_on_commit_callbacks(execute=True):
            response = client.post(url)

        assert response.status_code == 404
        assert mailoutbox == []

    def test_each_pending_row_carries_the_reminder_for_an_admin(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        invitations = [
            InvitationFactory(organization=roles.organization) for _ in range(2)
        ]
        client.force_login(roles.admin)

        response = client.get(
            reverse("account_organization", args=[roles.organization.pk])
        )

        page = BeautifulSoup(response.content.decode(), "html.parser")
        forms = {
            row["data-invitation"]: [f["action"] for f in row.select("form[method]")]
            for row in page.select("[data-invitation]")
        }
        assert forms == {str(i.pk): [self.url_for(i)] for i in invitations}


def menu_hrefs(response) -> list[str]:
    """The addresses in the organisation's "more" menu, in the order it draws them."""
    page = BeautifulSoup(response.content.decode(), "html.parser")
    return [link["href"] for link in page.select("[data-organization-actions] a[href]")]


class TestRenameOrganizationView:
    def url_for(self, organization) -> str:
        return reverse("account_organization_rename", args=[organization.pk])

    def test_a_visitor_is_sent_to_sign_in(self, client, organization_roles) -> None:
        url = self.url_for(organization_roles.organization)

        response = client.get(url)

        assert response.status_code == 302
        assert response["Location"] == f"{resolve_url('account_login')}?next={url}"

    def test_the_form_posts_back_to_this_page_and_cancel_returns_to_the_organisation(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.admin)
        url = self.url_for(roles.organization)

        response = client.get(url)

        assert main_form_actions(response) == [url]
        assert main_links(response) == [
            reverse("account_organization", args=[roles.organization.pk])
        ]

    def test_a_member_who_is_not_an_admin_is_refused_and_nothing_changes(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        original = roles.organization.name
        client.force_login(roles.member)
        url = self.url_for(roles.organization)

        got = client.get(url)
        posted = client.post(url, {"name": "Renamed"})

        assert (got.status_code, posted.status_code) == (403, 403)
        roles.organization.refresh_from_db()
        assert roles.organization.name == original

    @pytest.mark.parametrize("role", ["owner", "admin"])
    def test_an_owner_and_an_admin_rename_it_and_every_member_sees_the_new_name(
        self, client, organization_roles, role
    ) -> None:
        roles = organization_roles
        client.force_login(getattr(roles, role))
        url = self.url_for(roles.organization)

        shown = client.get(url)
        response = client.post(url, {"name": "Renamed"})

        assert shown.context["form"]["name"].value() == roles.organization.name
        assert response.status_code == 302
        assert response["Location"] == reverse(
            "account_organization", args=[roles.organization.pk]
        )
        levels = [message.level for message in get_messages(response.wsgi_request)]
        assert levels == [messages.SUCCESS]
        client.force_login(roles.member)
        page = client.get(response["Location"])
        assert page.context["organization"].name == "Renamed"

    def test_a_refused_name_changes_nothing_and_is_shown_on_its_field(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        original = roles.organization.name
        client.force_login(roles.admin)

        response = client.post(self.url_for(roles.organization), {"name": " "})

        assert response.status_code == 200
        assert response.context["form"].has_error("name", code="required")
        assert response.context["organization"].name == original
        roles.organization.refresh_from_db()
        assert roles.organization.name == original

    def test_the_menu_offers_renaming_to_an_admin_and_not_to_a_member(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        detail = reverse("account_organization", args=[roles.organization.pk])

        client.force_login(roles.admin)
        as_admin = menu_hrefs(client.get(detail))
        client.force_login(roles.member)
        as_member = menu_hrefs(client.get(detail))

        assert self.url_for(roles.organization) in as_admin
        assert self.url_for(roles.organization) not in as_member


class TestDeleteOrganizationView:
    def url_for(self, organization) -> str:
        return reverse("account_organization_delete", args=[organization.pk])

    def test_a_visitor_is_sent_to_sign_in(self, client, organization_roles) -> None:
        url = self.url_for(organization_roles.organization)

        response = client.get(url)

        assert response.status_code == 302
        assert response["Location"] == f"{resolve_url('account_login')}?next={url}"

    def test_the_page_names_the_organisation_posts_to_itself_and_cancel_goes_back(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.owner)
        url = self.url_for(roles.organization)

        response = client.get(url)

        assert roles.organization.name in main_of(response).get_text()
        assert main_form_actions(response) == [url]
        assert main_links(response) == [
            reverse("account_organization", args=[roles.organization.pk])
        ]

    def test_the_owner_of_another_organisation_is_not_the_owner_of_this_one(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        OrganizationFactory(owner=roles.member)
        client.force_login(roles.member)
        url = self.url_for(roles.organization)

        got = client.get(url)
        posted = client.post(url)

        assert (got.status_code, posted.status_code) == (403, 403)
        assert Organization.objects.filter(pk=roles.organization.pk).exists()

    @pytest.mark.parametrize("role", ["admin", "member"])
    def test_anyone_but_the_owner_is_refused_on_get_and_post(
        self, client, organization_roles, role
    ) -> None:
        roles = organization_roles
        client.force_login(getattr(roles, role))
        url = self.url_for(roles.organization)

        got = client.get(url)
        posted = client.post(url)

        assert (got.status_code, posted.status_code) == (403, 403)
        assert Organization.objects.filter(pk=roles.organization.pk).exists()

    def test_getting_the_page_deletes_nothing(self, client, organization_roles) -> None:
        roles = organization_roles
        client.force_login(roles.owner)

        response = client.get(self.url_for(roles.organization))

        assert response.status_code == 200
        assert Organization.objects.filter(pk=roles.organization.pk).exists()

    def test_the_owner_deletes_it_and_its_members_and_invitations_go_with_it(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        pending = InvitationFactory(organization=roles.organization)
        elsewhere = InvitationFactory()
        client.force_login(roles.owner)

        response = client.post(self.url_for(roles.organization))

        assert response.status_code == 302
        assert response["Location"] == reverse("account_organizations")
        levels = [message.level for message in get_messages(response.wsgi_request)]
        assert levels == [messages.SUCCESS]
        assert not Organization.objects.filter(pk=roles.organization.pk).exists()
        assert not OrganizationUser.objects.filter(
            organization_id=roles.organization.pk
        ).exists()
        assert not OrganizationInvitation.objects.filter(pk=pending.pk).exists()
        assert OrganizationInvitation.objects.filter(pk=elsewhere.pk).exists()
        assert not Organization.active.get_for_user(roles.member).exists()

    def test_an_organisation_with_no_owner_record_cannot_be_deleted_by_anyone(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        OrganizationOwner.objects.filter(organization=roles.organization).delete()
        client.force_login(roles.admin)

        response = client.post(self.url_for(roles.organization))

        assert response.status_code == 403
        assert Organization.objects.filter(pk=roles.organization.pk).exists()

    def test_the_menu_offers_deleting_last_and_only_to_the_owner(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        detail = reverse("account_organization", args=[roles.organization.pk])

        client.force_login(roles.owner)
        as_owner = menu_hrefs(client.get(detail))
        client.force_login(roles.admin)
        as_admin = menu_hrefs(client.get(detail))

        assert as_owner[-1] == self.url_for(roles.organization)
        assert self.url_for(roles.organization) not in as_admin


def request_of(client):
    """A request carrying the client's signed-in person and session."""
    request = RequestFactory().get("/")
    request.user = get_user_model().objects.get(pk=client.session["_auth_user_id"])
    request.session = client.session
    return request


def invitation_url(invitation) -> str:
    return reverse("account_organization_invitation", args=[invitation.guid])


def state_of(response) -> str | None:
    """The state the invitation page says it is in, by its ``data-state``."""
    found = BeautifulSoup(response.content.decode(), "html.parser").select_one(
        "[data-state]"
    )
    return found["data-state"] if found else None


def accepts(response) -> bool:
    """Say whether the page has a form that accepts the invitation."""
    page = BeautifulSoup(response.content.decode(), "html.parser")
    return bool(page.select("[data-state] [data-accept]"))


def invited(organization, address="invited@example.com", **kwargs):
    """A pending invitation, and a person whose confirmed address it was sent to."""
    invitation = InvitationFactory(
        organization=organization, invitee_identifier=address, **kwargs
    )
    person = EmailAddressFactory(
        email=address.lower(), user=UserFactory(email=address.lower())
    ).user
    return invitation, person


def invitation_page(client, state):
    """Open an invitation as a person in ``state``.

    Returns:
        The response, the invitation and its organisation.
    """
    inviter = UserFactory(first_name="Quentin", last_name="Inviter")
    organization = OrganizationFactory(name="Zyxwvut Guild", owner=inviter)
    address = f"invited-{state}@example.com"
    invitation, holder = invited(organization, address)
    if state == "open":
        client.force_login(holder)
    elif state == "member":
        organization.add_user(holder)
        client.force_login(holder)
    elif state == "other_address":
        client.force_login(
            EmailAddressFactory(email=f"stranger-{state}@example.com").user
        )
    elif state == "unconfirmed":
        client.force_login(
            EmailAddressFactory(
                email=address,
                user=UserFactory(email=f"other.login-{state}@example.com"),
                verified=False,
                primary=False,
            ).user
        )
    elif state == "unusable":
        organization.is_active = False
        organization.save()
        client.force_login(holder)
    return client.get(invitation_url(invitation)), invitation, organization


class TestInvitationView:
    def test_the_invited_person_is_shown_the_invitation_and_can_accept_or_wait(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        invitation, person = invited(roles.organization)
        client.force_login(person)

        response = client.get(invitation_url(invitation))

        assert response.status_code == 200
        assert state_of(response) == "open"
        assert response.context["organization"] == roles.organization
        assert accepts(response)
        assert reverse("account-center") in hrefs_in(response)

    @pytest.mark.parametrize(
        "state", ["signed_out", "unconfirmed", "other_address", "unusable"]
    )
    def test_a_state_that_is_not_the_invited_persons_own_gives_the_page_no_names(
        self, client, db, state
    ) -> None:
        response, _, _ = invitation_page(client, state)

        assert state_of(response) == state
        assert "organization" not in response.context
        assert "inviter_name" not in response.context

    def test_a_link_that_is_not_an_invitation_identifier_is_not_found(
        self, client, db
    ) -> None:
        response = client.get("/account/organizations/invitations/not-an-identifier/")

        assert response.status_code == 404

    def test_the_open_page_names_the_organisation_and_who_invited(
        self, client, db
    ) -> None:
        response, _, _ = invitation_page(client, "open")

        text = main_of(response).get_text(" ", strip=True)
        assert "Zyxwvut Guild" in text
        assert "Quentin Inviter" in text

    def test_the_member_page_names_the_organisation_but_not_who_invited(
        self, client, db
    ) -> None:
        response, _, _ = invitation_page(client, "member")

        text = main_of(response).get_text(" ", strip=True)
        assert "Zyxwvut Guild" in text
        assert "Quentin" not in text

    def test_the_unconfirmed_page_names_the_address_to_confirm(
        self, client, db
    ) -> None:
        response, invitation, _ = invitation_page(client, "unconfirmed")

        assert invitation.invitee_identifier in main_of(response).get_text()

    def test_each_state_explains_itself_apart_from_the_others(self, client, db) -> None:
        explained = {}
        for state in ("open", "unconfirmed", "other_address", "member", "unusable"):
            response, _, _ = invitation_page(client, state)
            card = main_of(response).select_one("[data-state-card] [data-state]")
            explained[state] = card.find_all(recursive=False)[0].get_text(
                " ", strip=True
            )

        assert len(set(explained.values())) == 5

    @pytest.mark.parametrize(
        "state", ["open", "unconfirmed", "member", "other_address", "unusable"]
    )
    def test_each_state_offers_its_own_way_on(self, client, db, state) -> None:
        response, invitation, organization = invitation_page(client, state)

        link = {
            "open": reverse("account-center"),
            "unconfirmed": reverse("account_email"),
            "member": reverse("account_organization", args=[organization.pk]),
            "other_address": reverse("account-center"),
            "unusable": reverse("account-center"),
        }[state]
        assert main_links(response) == [link]
        assert main_form_actions(response) == (
            [invitation_url(invitation)] if state in ("open", "unconfirmed") else []
        )

    def test_only_the_unconfirmed_form_asks_for_the_confirmation_email(
        self, client, db
    ) -> None:
        def field_names(response) -> set[str]:
            return {field["name"] for field in main_of(response).select("form [name]")}

        unconfirmed, _, _ = invitation_page(client, "unconfirmed")
        open_, _, _ = invitation_page(client, "open")

        assert "confirm_address" in field_names(unconfirmed)
        assert "confirm_address" not in field_names(open_)

    def test_asking_for_the_confirmation_email_reports_that_it_was_sent(
        self, client, db, mailoutbox
    ) -> None:
        _, invitation, _ = invitation_page(client, "unconfirmed")

        response = client.post(invitation_url(invitation), {"confirm_address": "1"})

        levels = [m.level for m in get_messages(response.wsgi_request)]
        assert messages.SUCCESS in levels
        assert messages.WARNING not in levels

    def test_accepting_makes_a_member_with_the_member_role_and_uses_the_invitation(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        invitation, person = invited(roles.organization)
        client.force_login(person)

        response = client.post(invitation_url(invitation))

        membership = OrganizationUser.objects.get(
            organization=roles.organization, user=person
        )
        invitation.refresh_from_db()
        assert response.status_code == 302
        assert response["Location"] == reverse(
            "account_organization", args=[roles.organization.pk]
        )
        assert [m.level for m in get_messages(response.wsgi_request)] == [
            messages.SUCCESS
        ]
        assert not membership.is_admin
        assert not OrganizationOwner.objects.filter(organization_user=membership)
        assert invitation.invitee == person
        assert pending_invitations(roles.organization) == []

    def test_getting_the_page_joins_nobody(self, client, organization_roles) -> None:
        roles = organization_roles
        invitation, person = invited(roles.organization)
        client.force_login(person)
        before = organization_state(roles.organization)

        client.get(invitation_url(invitation))

        assert organization_state(roles.organization) == before

    def test_accepting_twice_changes_nothing_the_second_time(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        invitation, person = invited(roles.organization)
        client.force_login(person)
        client.post(invitation_url(invitation))
        before = organization_state(roles.organization)

        response = client.post(invitation_url(invitation))

        assert response.status_code == 410
        assert state_of(response) == "unusable"
        assert organization_state(roles.organization) == before

    def test_a_case_different_address_still_holds_the_invitation(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        invitation, person = invited(roles.organization, "Mixed.Case@Example.com")
        client.force_login(person)

        response = client.get(invitation_url(invitation))

        assert state_of(response) == "open"

    @pytest.mark.parametrize("reason", ["accepted", "deleted", "inactive", "unknown"])
    def test_a_link_that_cannot_be_used_answers_gone_the_same_way(
        self, client, organization_roles, reason
    ) -> None:
        roles = organization_roles
        invitation, person = invited(roles.organization)
        url = invitation_url(invitation)
        if reason == "accepted":
            invitation.activate(person)
        if reason == "deleted":
            roles.organization.delete()
        if reason == "inactive":
            roles.organization.is_active = False
            roles.organization.save()
        if reason == "unknown":
            url = reverse("account_organization_invitation", args=[uuid.uuid4()])
        client.force_login(person)

        response = client.get(url)
        posted = client.post(url)

        assert (response.status_code, posted.status_code) == (410, 410)
        assert state_of(response) == "unusable"
        assert not accepts(response)

    def test_another_address_is_told_so_and_cannot_accept_even_by_post(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        invitation, _ = invited(roles.organization)
        stranger = EmailAddressFactory(email="stranger@example.com").user
        client.force_login(stranger)
        before = organization_state(roles.organization)

        got = client.get(invitation_url(invitation))
        posted = client.post(invitation_url(invitation))

        assert (got.status_code, posted.status_code) == (200, 200)
        assert state_of(got) == state_of(posted) == "other_address"
        assert not accepts(got)
        assert organization_state(roles.organization) == before

    def test_an_unconfirmed_address_is_offered_the_confirmation_email_not_accepting(
        self, client, organization_roles, mailoutbox
    ) -> None:
        roles = organization_roles
        invitation, _ = invited(roles.organization)
        person = EmailAddressFactory(
            email="invited@example.com",
            user=UserFactory(email="other.login@example.com"),
            verified=False,
            primary=False,
        ).user
        client.force_login(person)
        before = organization_state(roles.organization)

        got = client.get(invitation_url(invitation))
        accepted = client.post(invitation_url(invitation))

        assert state_of(got) == state_of(accepted) == "unconfirmed"
        assert response_has_link(got, reverse("account_email"))
        assert organization_state(roles.organization) == before
        assert mailoutbox == []

        sent = client.post(invitation_url(invitation), {"confirm_address": "1"})

        assert sent.status_code == 302
        assert sent["Location"] == invitation_url(invitation)
        assert [m.to for m in mailoutbox] == [["invited@example.com"]]
        assert organization_state(roles.organization) == before

    def test_confirming_an_address_is_refused_to_a_person_who_is_not_in_that_state(
        self, client, organization_roles, mailoutbox
    ) -> None:
        roles = organization_roles
        invitation, person = invited(roles.organization)
        client.force_login(person)

        response = client.post(invitation_url(invitation), {"confirm_address": "1"})

        assert response.status_code == 200
        assert state_of(response) == "open"
        assert mailoutbox == []

    def test_a_member_is_told_so_and_the_invitation_stays_pending(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        invitation = InvitationFactory(
            organization=roles.organization, invitee_identifier=roles.member.email
        )
        client.force_login(roles.member)
        before = organization_state(roles.organization)

        got = client.get(invitation_url(invitation))
        posted = client.post(invitation_url(invitation))

        assert (got.status_code, posted.status_code) == (200, 200)
        assert state_of(got) == state_of(posted) == "member"
        assert not accepts(got)
        assert organization_state(roles.organization) == before
        assert pending_invitations(roles.organization) == [invitation]

    @pytest.mark.parametrize("state", ["signed_out", "other_address", "unusable"])
    def test_a_page_that_serves_a_link_holds_back_the_names(
        self, client, db, state
    ) -> None:
        organization = OrganizationFactory(
            name="Zyxwvut Guild",
            owner=UserFactory(first_name="Quentin", last_name="Inviter"),
        )
        invitation, _ = invited(organization, "hidden.address@example.com")
        if state == "other_address":
            client.force_login(EmailAddressFactory(email="stranger@example.com").user)
        if state == "unusable":
            organization.is_active = False
            organization.save()

        response = client.get(invitation_url(invitation))

        body = response.content.decode()
        assert state_of(response) == state
        assert "Zyxwvut" not in body
        assert "Quentin" not in body
        assert "hidden.address" not in body

    def test_two_organisations_inviting_one_person_are_accepted_separately(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        elsewhere = OrganizationFactory()
        first, person = invited(roles.organization)
        second = InvitationFactory(
            organization=elsewhere, invitee_identifier="invited@example.com"
        )
        client.force_login(person)

        client.post(invitation_url(first))

        assert pending_invitations(elsewhere) == [second]
        assert state_of(client.get(invitation_url(second))) == "open"
        client.post(invitation_url(second))
        assert {o.pk for o in Organization.active.get_for_user(person)} == {
            roles.organization.pk,
            elsewhere.pk,
        }


def signed_out_links(response) -> list[str]:
    """The addresses the signed-out page offers, in the order it draws them."""
    page = BeautifulSoup(response.content.decode(), "html.parser")
    return [link["href"] for link in page.select("[data-state] a[href]")]


def next_of(href: str) -> list[str]:
    """What the address's ``next`` says, decoded."""
    return parse_qs(urlsplit(href).query)["next"]


def confirmation_link(mailoutbox) -> str:
    """The path of the confirmation link in the one email that carries it."""
    [link] = {
        match
        for mail in mailoutbox
        for match in re.findall(
            r"http://testserver(/\S*confirm-email/\S+/)\s", mail.body
        )
    }
    return link


class TestInvitationSignedOut:
    def test_the_visitor_is_offered_sign_up_first_and_sign_in_each_returning_here(
        self, client, organization_roles
    ) -> None:
        invitation = InvitationFactory(organization=organization_roles.organization)
        url = invitation_url(invitation)

        response = client.get(url)

        signup, login = signed_out_links(response)
        assert state_of(response) == "signed_out"
        assert (urlsplit(signup).path, urlsplit(login).path) == (
            reverse("account_signup"),
            reverse("account_login"),
        )
        assert next_of(signup) == next_of(login) == [url]

    def test_sign_up_is_not_offered_when_it_is_closed(
        self, client, organization_roles, monkeypatch
    ) -> None:
        monkeypatch.setattr(
            "demo.adapter.DemoAccountAdapter.is_open_for_signup",
            lambda self, request: False,
            raising=False,
        )
        invitation = InvitationFactory(organization=organization_roles.organization)

        links = signed_out_links(client.get(invitation_url(invitation)))

        assert [urlsplit(link).path for link in links] == [reverse("account_login")]

    def test_a_link_that_cannot_be_used_offers_the_visitor_no_way_in(
        self, client, organization_roles
    ) -> None:
        organization = organization_roles.organization
        invitation = InvitationFactory(organization=organization)
        organization.is_active = False
        organization.save()

        response = client.get(invitation_url(invitation))

        page = BeautifulSoup(response.content.decode(), "html.parser")
        assert state_of(response) == "unusable"
        assert page.select("[data-state] a, [data-state] button") == []

    def test_a_person_signs_up_confirms_the_address_and_joins_sc_002(
        self, client, organization_roles, mailoutbox, settings
    ) -> None:
        settings.ACCOUNT_RATE_LIMITS = False
        roles = organization_roles
        address = "brand.new@example.com"
        invitation = InvitationFactory(
            organization=roles.organization, invitee_identifier=address
        )
        url = invitation_url(invitation)
        signup = signed_out_links(client.get(url))[0]

        signed_up = client.post(
            signup,
            {
                "email": address,
                "password1": "a-long-unusual-passphrase",
                "password2": "a-long-unusual-passphrase",
            },
        )

        assert signed_up.status_code == 302
        assert signed_up["Location"] == url
        waiting = client.get(url)
        assert state_of(waiting) == "unconfirmed"
        assert not OrganizationUser.objects.filter(
            organization=roles.organization, user__email=address
        ).exists()

        link = confirmation_link(mailoutbox)
        client.post(link)
        reopened = client.get(url)
        assert state_of(reopened) == "open"

        joined = client.post(url)

        assert joined.status_code == 302
        membership = OrganizationUser.objects.get(
            organization=roles.organization, user__email=address
        )
        assert not membership.is_admin
        assert pending_invitations(roles.organization) == []

    def test_a_person_with_an_account_signs_in_and_is_back_at_the_invitation(
        self, client, organization_roles, settings
    ) -> None:
        settings.ACCOUNT_RATE_LIMITS = False
        roles = organization_roles
        invitation, person = invited(roles.organization)
        url = invitation_url(invitation)
        login = signed_out_links(client.get(url))[1]

        response = client.post(
            login, {"login": "invited@example.com", "password": "password"}
        )

        assert response.status_code == 302
        assert response["Location"] == url
        assert state_of(client.get(url)) == "open"
        client.post(url)
        assert roles.organization.users.filter(pk=person.pk).exists()


def routed_names(patterns) -> list[str]:
    """Every route name and module of a view in the URLconf, at any depth."""
    found = []
    for pattern in patterns:
        if hasattr(pattern, "url_patterns"):
            found += routed_names(pattern.url_patterns)
        else:
            found += [pattern.name or "", pattern.callback.__module__]
    return found


class TestDjangoOrganizationsRegistrationIsUnreachable:
    def test_no_route_of_the_suites_urls_names_its_registration_form(self) -> None:
        names = routed_names(get_resolver().url_patterns)

        assert len(names) > 10
        assert [n for n in names if n.startswith("organizations.")] == []
        assert "invitations_register" not in names
        assert "invitations_create" not in names

    def test_its_registration_route_does_not_answer(self, client, db) -> None:
        invitation = InvitationFactory()

        response = client.get(f"/invitations/{invitation.guid}/")

        assert response.status_code == 404


WITHOUT_ALLAUTH_SIGNED_OUT = textwrap.dedent(
    """
    import json

    import django

    django.setup()

    from django.contrib.auth import get_user_model
    from django.core.management import call_command
    from django.test import Client
    from django.urls import reverse
    from organizations.models import Organization, OrganizationInvitation

    call_command("migrate", verbosity=0)
    user = get_user_model().objects.create_user("person", password="password")
    organization = Organization.objects.create(name="Wide Guild")
    organization.add_user(user)
    invitation = OrganizationInvitation.objects.create(
        organization=organization, invited_by=user, invitee_identifier="a@example.com"
    )
    path = reverse("account_organization_invitation", args=[invitation.guid])
    response = Client().get(path)

    print(json.dumps({
        "path": path,
        "status": response.status_code,
        "page": response.content.decode(),
    }))
    """
)


@pytest.fixture(scope="module")
def signed_out_without_allauth(run_in_subprocess) -> dict:
    return run_in_subprocess(
        "tests.settings_without_allauth", WITHOUT_ALLAUTH_SIGNED_OUT
    )


@pytest.mark.slow
class TestInvitationSignedOutWithoutAllauth:
    def test_the_visitor_is_offered_the_projects_sign_in_returning_here(
        self, signed_out_without_allauth, settings
    ) -> None:
        result = signed_out_without_allauth
        page = BeautifulSoup(result["page"], "html.parser")
        links = [link["href"] for link in page.select("[data-state] a[href]")]

        assert result["status"] == 200
        assert [urlsplit(link).path for link in links] == [settings.LOGIN_URL]
        assert next_of(links[0]) == [result["path"]]


class TestLeaveOrganizationView:
    def url_for(self, organization) -> str:
        return reverse("account_organization_leave", args=[organization.pk])

    def test_a_visitor_is_sent_to_sign_in(self, client, organization_roles) -> None:
        url = self.url_for(organization_roles.organization)

        response = client.get(url)

        assert response.status_code == 302
        assert response["Location"] == f"{resolve_url('account_login')}?next={url}"

    def test_leaving_withdraws_the_invitations_the_person_sent_here(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        elsewhere = OrganizationFactory()
        elsewhere.add_user(roles.admin)
        InvitationFactory(organization=roles.organization, invited_by=roles.admin)
        kept = InvitationFactory(
            organization=roles.organization, invited_by=roles.owner
        )
        other = InvitationFactory(organization=elsewhere, invited_by=roles.admin)
        client.force_login(roles.admin)

        response = client.post(self.url_for(roles.organization))

        assert response.status_code == 302
        assert pending_invitations(roles.organization) == [kept]
        assert pending_invitations(elsewhere) == [other]

    def test_the_page_names_the_organisation_posts_to_itself_and_cancel_goes_back(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.member)
        url = reverse("account_organization_leave", args=[roles.organization.pk])

        response = client.get(url)

        assert roles.organization.name in main_of(response).get_text()
        assert main_form_actions(response) == [url]
        assert main_links(response) == [
            reverse("account_organization", args=[roles.organization.pk])
        ]

    def test_the_owner_is_offered_handing_over_deleting_or_going_back(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        pk = roles.organization.pk
        client.force_login(roles.owner)

        response = client.get(reverse("account_organization_leave", args=[pk]))

        assert roles.organization.name in main_of(response).get_text()
        assert main_form_actions(response) == []
        assert main_links(response) == [
            reverse("account_organization_handover", args=[pk]),
            reverse("account_organization_delete", args=[pk]),
            reverse("account_organization", args=[pk]),
        ]

    def test_the_owners_page_has_a_title_of_its_own(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        url = reverse("account_organization_leave", args=[roles.organization.pk])
        titles = {}
        for role in ("owner", "member"):
            client.force_login(getattr(roles, role))
            response = client.get(url)
            titles[role] = main_of(response).select_one("h1").get_text(strip=True)

        assert titles["member"] == str(LeaveOrganizationView.page_title)
        assert titles["owner"] != titles["member"]

    def test_a_member_who_owns_another_organisation_can_leave_this_one(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        OrganizationFactory(owner=roles.member)
        client.force_login(roles.member)

        response = client.post(
            reverse("account_organization_leave", args=[roles.organization.pk])
        )

        assert response.status_code == 302
        assert not OrganizationUser.objects.filter(
            organization=roles.organization, user=roles.member
        ).exists()

    @pytest.mark.parametrize("role", ["admin", "member"])
    def test_getting_the_page_asks_a_non_owner_to_confirm_and_leaves_nothing(
        self, client, organization_roles, role
    ) -> None:
        roles = organization_roles
        client.force_login(getattr(roles, role))
        before = organization_state(roles.organization)

        response = client.get(self.url_for(roles.organization))

        assert response.status_code == 200
        assert "mvp_accounts/organizations/leave.html" in [
            t.name for t in response.templates
        ]
        assert organization_state(roles.organization) == before

    @pytest.mark.parametrize("role", ["admin", "member"])
    def test_confirming_removes_the_person_and_only_them(
        self, client, organization_roles, role
    ) -> None:
        roles = organization_roles
        person = getattr(roles, role)
        client.force_login(person)

        response = client.post(self.url_for(roles.organization))

        assert response.status_code == 302
        assert response["Location"] == reverse("account_organizations")
        assert [m.level for m in get_messages(response.wsgi_request)] == [
            messages.SUCCESS
        ]
        assert not Organization.active.get_for_user(person).exists()
        remaining = {
            m.user_id
            for m in OrganizationUser.objects.filter(organization=roles.organization)
        }
        assert remaining == {
            u.pk for u in (roles.owner, roles.admin, roles.member) if u != person
        }
        assert roles.organization.is_owner(roles.owner)

    def test_the_organisation_is_gone_from_their_list_and_their_current_moves_on(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        other = OrganizationFactory(name="Zzz Other", owner=roles.owner)
        other.add_user(roles.member)
        client.force_login(roles.member)
        session = client.session
        session[CurrentOrganization.session_key] = roles.organization.pk
        session.save()
        assert get_current_organization(request_of(client)) == roles.organization

        client.post(self.url_for(roles.organization))

        listing = client.get(LIST_URL)
        assert [o.pk for o in listing.context["organizations"]] == [other.pk]
        assert get_current_organization(request_of(client)) == other

    def test_the_owner_is_told_to_hand_over_or_delete_and_nothing_changes(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.owner)
        before = organization_state(roles.organization)

        got = client.get(self.url_for(roles.organization))
        posted = client.post(self.url_for(roles.organization))

        assert (got.status_code, posted.status_code) == (200, 200)
        for response in (got, posted):
            assert "mvp_accounts/organizations/leave_owner.html" in [
                t.name for t in response.templates
            ]
            assert reverse(
                "account_organization_delete", args=[roles.organization.pk]
            ) in hrefs_in(response)
            assert list(get_messages(response.wsgi_request)) == []
        assert organization_state(roles.organization) == before
        assert roles.organization.is_owner(roles.owner)

    def test_an_organisation_with_no_owner_record_lets_a_member_leave(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        OrganizationOwner.objects.filter(organization=roles.organization).delete()
        client.force_login(roles.admin)

        response = client.post(self.url_for(roles.organization))

        assert response.status_code == 302
        assert not Organization.active.get_for_user(roles.admin).exists()

    def test_the_menu_offers_leaving_to_every_role(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        detail = reverse("account_organization", args=[roles.organization.pk])
        leave = self.url_for(roles.organization)

        offered = {}
        for role in ("owner", "admin", "member"):
            client.force_login(getattr(roles, role))
            offered[role] = leave in menu_hrefs(client.get(detail))

        assert offered == {"owner": True, "admin": True, "member": True}


def membership_of(user, organization) -> OrganizationUser:
    """The person's membership of the organisation, read again."""
    return OrganizationUser.objects.get(user=user, organization=organization)


def role_forms_of(response) -> dict[str, list[tuple[str, str]]]:
    """The role changes each member's row offers: the address and the role posted."""
    page = BeautifulSoup(response.content.decode(), "html.parser")
    return {
        row["data-member"]: [
            (form["action"], form.select_one("[name=role]")["value"])
            for form in page.select("form[data-role-change]")
            if form["id"] in {button["form"] for button in row.select("[form]")}
        ]
        for row in page.select("[data-member]")
    }


class TestChangeMemberRoleView:
    def url_for(self, organization, user) -> str:
        return reverse(
            "account_organization_member_role", args=[organization.pk, user.pk]
        )

    def test_a_visitor_is_sent_to_sign_in(self, client, organization_roles) -> None:
        roles = organization_roles
        url = self.url_for(roles.organization, roles.member)

        response = client.post(url, {"role": "admin"})

        assert response.status_code == 302
        assert response["Location"] == f"{resolve_url('account_login')}?next={url}"

    def test_only_a_post_is_answered(self, client, organization_roles) -> None:
        roles = organization_roles
        client.force_login(roles.owner)

        response = client.get(self.url_for(roles.organization, roles.member))

        assert response.status_code == 405

    def test_a_member_who_is_not_an_admin_is_refused_and_nothing_changes(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        other = UserFactory()
        roles.organization.add_user(other)
        client.force_login(roles.member)
        before = organization_state(roles.organization)

        response = client.post(
            self.url_for(roles.organization, other), {"role": "admin"}
        )

        assert response.status_code == 403
        assert organization_state(roles.organization) == before

    @pytest.mark.parametrize("role", ["owner", "admin"])
    def test_an_owner_and_an_admin_make_a_member_an_admin_and_nobody_else_moves(
        self, client, organization_roles, role
    ) -> None:
        roles = organization_roles
        bystander = UserFactory()
        roles.organization.add_user(bystander)
        client.force_login(getattr(roles, role))

        response = client.post(
            self.url_for(roles.organization, roles.member), {"role": "admin"}
        )

        assert response.status_code == 302
        assert response["Location"] == reverse(
            "account_organization", args=[roles.organization.pk]
        )
        assert [m.level for m in get_messages(response.wsgi_request)] == [
            messages.SUCCESS
        ]
        assert membership_of(roles.member, roles.organization).is_admin
        assert not membership_of(bystander, roles.organization).is_admin
        assert membership_of(roles.admin, roles.organization).is_admin
        assert roles.organization.is_owner(roles.owner)

    @pytest.mark.parametrize("role", ["owner", "admin"])
    def test_an_owner_and_an_admin_make_an_admin_a_member_and_the_page_shows_it(
        self, client, organization_roles, role
    ) -> None:
        roles = organization_roles
        other = UserFactory()
        roles.organization.add_user(other, is_admin=True)
        client.force_login(getattr(roles, role))

        response = client.post(
            self.url_for(roles.organization, other), {"role": "member"}, follow=True
        )

        assert not membership_of(other, roles.organization).is_admin
        assert membership_of(roles.admin, roles.organization).is_admin
        shown = {m["user"]: m["role"] for m in members_of(response)}
        assert shown[str(other.pk)] == "member"

    def test_changing_to_the_role_a_member_already_has_changes_nothing(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.owner)
        before = organization_state(roles.organization)

        response = client.post(
            self.url_for(roles.organization, roles.member), {"role": "member"}
        )

        assert response.status_code == 302
        assert organization_state(roles.organization) == before

    @pytest.mark.parametrize("role", ["owner", "admin"])
    def test_the_owners_role_is_refused_and_nothing_changes(
        self, client, organization_roles, role
    ) -> None:
        roles = organization_roles
        client.force_login(getattr(roles, role))
        before = organization_state(roles.organization)

        response = client.post(
            self.url_for(roles.organization, roles.owner), {"role": "member"}
        )

        assert response.status_code == 403
        assert organization_state(roles.organization) == before

    @pytest.mark.parametrize("data", [{}, {"role": "owner"}, {"role": "nonsense"}])
    def test_a_role_that_is_not_admin_or_member_changes_nothing_and_says_so(
        self, client, organization_roles, data
    ) -> None:
        roles = organization_roles
        client.force_login(roles.owner)
        before = organization_state(roles.organization)

        response = client.post(self.url_for(roles.organization, roles.member), data)

        assert response.status_code == 302
        assert [m.level for m in get_messages(response.wsgi_request)] == [
            messages.ERROR
        ]
        assert organization_state(roles.organization) == before

    def test_a_person_of_another_organisation_is_not_found_and_no_row_changes(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        elsewhere = OrganizationFactory()
        stranger = UserFactory()
        elsewhere.add_user(stranger)
        client.force_login(roles.owner)
        before = (organization_state(roles.organization), organization_state(elsewhere))

        response = client.post(
            self.url_for(roles.organization, stranger), {"role": "admin"}
        )

        assert response.status_code == 404
        assert (
            organization_state(roles.organization),
            organization_state(elsewhere),
        ) == before

    def test_a_person_of_no_organisation_is_not_found(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.owner)

        response = client.post(
            self.url_for(roles.organization, UserFactory()), {"role": "admin"}
        )

        assert response.status_code == 404

    def test_the_row_offers_the_opposite_role_to_an_admin_and_nothing_to_a_member(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        detail = reverse("account_organization", args=[roles.organization.pk])

        client.force_login(roles.admin)
        as_admin = role_forms_of(client.get(detail))
        client.force_login(roles.member)
        as_member = role_forms_of(client.get(detail))

        assert as_admin == {
            str(roles.owner.pk): [],
            str(roles.admin.pk): [
                (self.url_for(roles.organization, roles.admin), "member")
            ],
            str(roles.member.pk): [
                (self.url_for(roles.organization, roles.member), "admin")
            ],
        }
        assert all(forms == [] for forms in as_member.values())


def row_hrefs_of(response, user) -> list[str]:
    """The addresses the member's row links to, in the order it draws them."""
    page = BeautifulSoup(response.content.decode(), "html.parser")
    row = page.select_one(f'[data-member="{user.pk}"]')
    return [link["href"] for link in row.select("a[href]")]


class TestRemoveMemberView:
    def url_for(self, organization, user) -> str:
        return reverse(
            "account_organization_member_remove", args=[organization.pk, user.pk]
        )

    def test_a_visitor_is_sent_to_sign_in(self, client, organization_roles) -> None:
        roles = organization_roles
        url = self.url_for(roles.organization, roles.member)

        response = client.get(url)

        assert response.status_code == 302
        assert response["Location"] == f"{resolve_url('account_login')}?next={url}"

    def test_the_page_names_the_member_posts_to_itself_and_cancel_goes_back(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.admin)
        url = reverse(
            "account_organization_member_remove",
            args=[roles.organization.pk, roles.member.pk],
        )

        response = client.get(url)

        assert roles.member.email in main_of(response).get_text()
        assert main_form_actions(response) == [url]
        assert main_links(response) == [
            reverse("account_organization", args=[roles.organization.pk])
        ]

    def test_a_member_who_is_not_an_admin_is_refused_and_nothing_changes(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        other = UserFactory()
        roles.organization.add_user(other)
        client.force_login(roles.member)
        url = self.url_for(roles.organization, other)
        before = organization_state(roles.organization)

        got = client.get(url)
        posted = client.post(url)

        assert (got.status_code, posted.status_code) == (403, 403)
        assert organization_state(roles.organization) == before

    def test_removing_a_member_withdraws_the_invitations_they_sent_here(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        elsewhere = OrganizationFactory()
        elsewhere.add_user(roles.admin)
        InvitationFactory(organization=roles.organization, invited_by=roles.admin)
        kept = InvitationFactory(
            organization=roles.organization, invited_by=roles.owner
        )
        other = InvitationFactory(organization=elsewhere, invited_by=roles.admin)
        client.force_login(roles.owner)

        response = client.post(self.url_for(roles.organization, roles.admin))

        assert response.status_code == 302
        assert pending_invitations(roles.organization) == [kept]
        assert pending_invitations(elsewhere) == [other]

    @pytest.mark.parametrize("role", ["owner", "admin"])
    def test_getting_the_page_asks_to_confirm_and_removes_nobody(
        self, client, organization_roles, role
    ) -> None:
        roles = organization_roles
        client.force_login(getattr(roles, role))
        before = organization_state(roles.organization)

        response = client.get(self.url_for(roles.organization, roles.member))

        assert response.status_code == 200
        assert "mvp_accounts/organizations/remove_member.html" in [
            t.name for t in response.templates
        ]
        assert organization_state(roles.organization) == before

    def test_the_page_identifies_the_member_by_their_email_once(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.owner)

        response = client.get(self.url_for(roles.organization, roles.member))

        page = BeautifulSoup(response.content.decode(), "html.parser")
        shown = [
            node.get_text(strip=True) for node in page.select("[data-member-email]")
        ]
        assert shown == [roles.member.email]

    @pytest.mark.parametrize("role", ["owner", "admin"])
    def test_an_owner_and_an_admin_remove_a_member_and_only_them(
        self, client, organization_roles, role
    ) -> None:
        roles = organization_roles
        bystander = UserFactory()
        roles.organization.add_user(bystander)
        client.force_login(getattr(roles, role))

        response = client.post(self.url_for(roles.organization, roles.member))

        assert response.status_code == 302
        assert response["Location"] == reverse(
            "account_organization", args=[roles.organization.pk]
        )
        assert [m.level for m in get_messages(response.wsgi_request)] == [
            messages.SUCCESS
        ]
        assert not Organization.active.get_for_user(roles.member).exists()
        remaining = {
            m.user_id
            for m in OrganizationUser.objects.filter(organization=roles.organization)
        }
        assert remaining == {
            roles.owner.pk,
            roles.admin.pk,
            bystander.pk,
        }
        assert roles.organization.is_owner(roles.owner)

    def test_an_admin_is_removed_like_a_member(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        other = UserFactory()
        roles.organization.add_user(other, is_admin=True)
        client.force_login(roles.admin)

        response = client.post(self.url_for(roles.organization, other))

        assert response.status_code == 302
        assert not Organization.active.get_for_user(other).exists()

    @pytest.mark.parametrize("role", ["owner", "admin"])
    def test_the_owner_cannot_be_removed(
        self, client, organization_roles, role
    ) -> None:
        roles = organization_roles
        client.force_login(getattr(roles, role))
        url = self.url_for(roles.organization, roles.owner)
        before = organization_state(roles.organization)

        got = client.get(url)
        posted = client.post(url)

        assert (got.status_code, posted.status_code) == (403, 403)
        assert organization_state(roles.organization) == before

    def test_an_admin_cannot_remove_themselves_and_leaves_instead(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.admin)
        url = self.url_for(roles.organization, roles.admin)
        before = organization_state(roles.organization)

        got = client.get(url)
        posted = client.post(url)

        assert (got.status_code, posted.status_code) == (403, 403)
        assert organization_state(roles.organization) == before

    def test_a_person_of_another_organisation_is_not_found_and_no_row_changes(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        elsewhere = OrganizationFactory()
        stranger = UserFactory()
        elsewhere.add_user(stranger)
        client.force_login(roles.owner)
        url = self.url_for(roles.organization, stranger)
        before = (organization_state(roles.organization), organization_state(elsewhere))

        got = client.get(url)
        posted = client.post(url)

        assert (got.status_code, posted.status_code) == (404, 404)
        assert (
            organization_state(roles.organization),
            organization_state(elsewhere),
        ) == before

    def test_a_person_removed_can_be_invited_again(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.owner)
        client.post(self.url_for(roles.organization, roles.member))

        response = client.post(
            reverse("account_organization_invite", args=[roles.organization.pk]),
            {"address": roles.member.email},
        )

        assert response.status_code == 302
        assert [
            i.invitee_identifier for i in pending_invitations(roles.organization)
        ] == [roles.member.email]

    def test_the_row_links_to_removing_for_an_admin_except_for_the_owner_and_themselves(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        detail = reverse("account_organization", args=[roles.organization.pk])

        client.force_login(roles.admin)
        as_admin = client.get(detail)
        client.force_login(roles.member)
        as_member = client.get(detail)

        assert self.url_for(roles.organization, roles.member) in row_hrefs_of(
            as_admin, roles.member
        )
        assert row_hrefs_of(as_admin, roles.owner) == []
        assert row_hrefs_of(as_admin, roles.admin) == []
        assert all(
            self.url_for(roles.organization, user) not in hrefs_in(as_member)
            for user in (roles.owner, roles.admin, roles.member)
        )


class TestHandoverView:
    def url_for(self, organization) -> str:
        return reverse("account_organization_handover", args=[organization.pk])

    def test_a_visitor_is_sent_to_sign_in(self, client, organization_roles) -> None:
        url = self.url_for(organization_roles.organization)

        response = client.get(url)

        assert response.status_code == 302
        assert response["Location"] == f"{resolve_url('account_login')}?next={url}"

    def test_the_form_posts_back_to_this_page_and_cancel_returns_to_the_organisation(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.owner)
        url = reverse("account_organization_handover", args=[roles.organization.pk])

        response = client.get(url)

        assert main_form_actions(response) == [url]
        assert main_links(response) == [
            reverse("account_organization", args=[roles.organization.pk])
        ]

    def test_with_nobody_to_hand_it_to_it_offers_deleting_or_going_back(
        self, client, db
    ) -> None:
        organization = OrganizationFactory()
        client.force_login(organization.owner.organization_user.user)

        response = client.get(
            reverse("account_organization_handover", args=[organization.pk])
        )

        assert main_form_actions(response) == []
        assert main_links(response) == [
            reverse("account_organization_delete", args=[organization.pk]),
            reverse("account_organization", args=[organization.pk]),
        ]

    def test_the_owner_of_another_organisation_is_not_the_owner_of_this_one(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        OrganizationFactory(owner=roles.member)
        client.force_login(roles.member)
        url = reverse("account_organization_handover", args=[roles.organization.pk])

        got = client.get(url)
        posted = client.post(url, {"member": str(roles.admin.pk)})

        assert (got.status_code, posted.status_code) == (403, 403)
        assert Organization.objects.get(pk=roles.organization.pk).is_owner(roles.owner)

    @pytest.mark.parametrize("role", ["admin", "member"])
    def test_anyone_but_the_owner_is_refused_on_get_and_post_and_nothing_changes(
        self, client, organization_roles, role
    ) -> None:
        roles = organization_roles
        person = getattr(roles, role)
        client.force_login(person)
        url = self.url_for(roles.organization)
        before = organization_state(roles.organization)

        got = client.get(url)
        posted = client.post(url, {"member": str(person.pk)})

        assert (got.status_code, posted.status_code) == (403, 403)
        assert organization_state(roles.organization) == before

    def test_the_page_offers_a_tom_select_of_the_other_members_and_renders_its_media(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.owner)

        response = client.get(self.url_for(roles.organization))

        assert response.status_code == 200
        assert "mvp_accounts/organizations/handover.html" in [
            t.name for t in response.templates
        ]
        page = BeautifulSoup(response.content.decode(), "html.parser")
        select = page.select_one("select[name=member][data-tom-select]")
        assert {o["value"] for o in select.select("option[value]") if o["value"]} == {
            str(roles.admin.pk),
            str(roles.member.pk),
        }
        assert page.select("script[src*='tomselect.js']")
        assert page.select("link[href*='tomselect.css']")
        assert not page.select("input[type=radio]")

    def test_getting_the_page_changes_nothing(self, client, organization_roles) -> None:
        roles = organization_roles
        client.force_login(roles.owner)
        before = organization_state(roles.organization)

        client.get(self.url_for(roles.organization))

        assert organization_state(roles.organization) == before

    @pytest.mark.parametrize("chosen", ["member", "admin"])
    def test_choosing_a_member_makes_them_owner_and_the_former_owner_stays_admin(
        self, client, organization_roles, chosen
    ) -> None:
        roles = organization_roles
        person = getattr(roles, chosen)
        client.force_login(roles.owner)

        response = client.post(
            self.url_for(roles.organization), {"member": str(person.pk)}
        )

        assert response.status_code == 302
        assert response["Location"] == reverse(
            "account_organization", args=[roles.organization.pk]
        )
        assert [m.level for m in get_messages(response.wsgi_request)] == [
            messages.SUCCESS
        ]
        organization = Organization.objects.get(pk=roles.organization.pk)
        assert organization.is_owner(person)
        assert not organization.is_owner(roles.owner)
        assert membership_of(person, organization).is_admin
        assert membership_of(roles.owner, organization).is_admin
        assert OrganizationOwner.objects.filter(organization=organization).count() == 1

    def test_the_former_owner_is_no_longer_offered_or_allowed_the_owners_pages(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.owner)
        client.post(self.url_for(roles.organization), {"member": str(roles.member.pk)})
        detail = reverse("account_organization", args=[roles.organization.pk])

        menu = menu_hrefs(client.get(detail))

        assert self.url_for(roles.organization) not in menu
        assert (
            reverse("account_organization_delete", args=[roles.organization.pk])
            not in menu
        )
        assert client.get(self.url_for(roles.organization)).status_code == 403

    def test_the_former_owner_may_leave_once_they_have_handed_over(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.owner)
        client.post(self.url_for(roles.organization), {"member": str(roles.member.pk)})

        client.force_login(roles.owner)
        left = client.post(
            reverse("account_organization_leave", args=[roles.organization.pk])
        )

        assert left.status_code == 302
        assert not Organization.active.get_for_user(roles.owner).exists()

    @pytest.mark.parametrize("which", ["outsider", "owner", "nothing", "garbage"])
    def test_a_value_that_is_not_another_member_is_refused_and_nothing_changes(
        self, client, organization_roles, which
    ) -> None:
        roles = organization_roles
        outsider = UserFactory()
        OrganizationFactory().add_user(outsider)
        value = {
            "outsider": str(outsider.pk),
            "owner": str(roles.owner.pk),
            "nothing": "",
            "garbage": "nonsense",
        }[which]
        client.force_login(roles.owner)
        before = organization_state(roles.organization)

        response = client.post(self.url_for(roles.organization), {"member": value})

        assert response.status_code == 200
        assert response.context["form"].has_error("member")
        assert organization_state(roles.organization) == before
        assert roles.organization.is_owner(roles.owner)

    def test_an_organisation_with_no_other_member_shows_no_form_and_offers_deleting(
        self, client, db
    ) -> None:
        organization = OrganizationFactory()
        owner = organization.owner.organization_user.user
        client.force_login(owner)
        before = organization_state(organization)

        got = client.get(self.url_for(organization))
        posted = client.post(self.url_for(organization), {"member": str(owner.pk)})

        for response in (got, posted):
            assert response.status_code == 200
            page = BeautifulSoup(response.content.decode(), "html.parser")
            assert not page.select("select, form[method=post] [name=member]")
            assert reverse("account_organization_delete", args=[organization.pk]) in (
                hrefs_in(response)
            )
        assert organization_state(organization) == before

    def test_the_menu_offers_handing_over_to_the_owner_between_renaming_and_leaving(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        detail = reverse("account_organization", args=[roles.organization.pk])
        pk = roles.organization.pk

        client.force_login(roles.owner)
        as_owner = menu_hrefs(client.get(detail))
        client.force_login(roles.admin)
        as_admin = menu_hrefs(client.get(detail))

        assert as_owner == [
            reverse("account_organization_rename", args=[pk]),
            self.url_for(roles.organization),
            reverse("account_organization_leave", args=[pk]),
            reverse("account_organization_delete", args=[pk]),
        ]
        assert self.url_for(roles.organization) not in as_admin

    def test_the_owners_leave_page_links_to_handing_over(
        self, client, organization_roles
    ) -> None:
        roles = organization_roles
        client.force_login(roles.owner)

        response = client.get(
            reverse("account_organization_leave", args=[roles.organization.pk])
        )

        assert self.url_for(roles.organization) in hrefs_in(response)


class TestSwitchOrganizationView:
    URL = "/account/organizations/switch/"

    @pytest.fixture
    def person(self, signed_in_client):
        return signed_in_client.user

    @pytest.fixture
    def alpha(self, person):
        return OrganizationFactory(name="Alpha", owner=person)

    @pytest.fixture
    def beta(self, person):
        organization = OrganizationFactory(name="Beta", owner=UserFactory())
        organization.add_user(person)
        return organization

    @staticmethod
    def working_in(client):
        """What a page of the demo reports as the organisation worked in."""
        return client.get(reverse("working_in")).context["organization"]

    def test_the_route_is_named_and_points_at_the_switch_address(self) -> None:
        assert reverse("account_organization_switch") == self.URL

    def test_a_visitor_is_sent_to_sign_in(self, client, db) -> None:
        response = client.post(self.URL, {"organization": "1"})

        assert response.status_code == 302
        assert response["Location"].startswith(resolve_url("account_login"))

    def test_only_a_post_is_answered(self, signed_in_client) -> None:
        assert signed_in_client.get(self.URL).status_code == 405

    def test_it_switches_and_the_choice_holds_on_other_pages(
        self, signed_in_client, alpha, beta
    ) -> None:
        assert self.working_in(signed_in_client) == alpha

        signed_in_client.post(self.URL, {"organization": beta.pk})

        assert self.working_in(signed_in_client) == beta
        assert signed_in_client.get(reverse("overview")).status_code == 200
        assert self.working_in(signed_in_client) == beta

    def test_what_a_host_view_reads_is_what_was_chosen(
        self, signed_in_client, person, alpha, beta
    ) -> None:
        signed_in_client.post(self.URL, {"organization": beta.pk})

        request = RequestFactory().get("/")
        request.user = person
        request.session = signed_in_client.session
        assert get_current_organization(request) == beta

    def test_it_can_switch_back(self, signed_in_client, alpha, beta) -> None:
        signed_in_client.post(self.URL, {"organization": beta.pk})
        signed_in_client.post(self.URL, {"organization": alpha.pk})

        assert self.working_in(signed_in_client) == alpha

    def test_an_organisation_the_person_does_not_belong_to_changes_nothing(
        self, signed_in_client, alpha, beta
    ) -> None:
        signed_in_client.post(self.URL, {"organization": beta.pk})
        stranger = OrganizationFactory(name="Aardvark")

        response = signed_in_client.post(self.URL, {"organization": stranger.pk})

        assert self.working_in(signed_in_client) == beta
        assert response.status_code == 302
        levels = [message.level for message in get_messages(response.wsgi_request)]
        assert levels == [messages.ERROR]

    def test_an_inactive_organisation_changes_nothing(
        self, signed_in_client, person, alpha
    ) -> None:
        dormant = OrganizationFactory(name="Aardvark", owner=person, is_active=False)

        signed_in_client.post(self.URL, {"organization": dormant.pk})

        assert self.working_in(signed_in_client) == alpha

    @pytest.mark.parametrize("value", [None, "", "abc", "-1", "99999999999999999999"])
    def test_a_missing_or_malformed_choice_changes_nothing(
        self, signed_in_client, alpha, beta, value
    ) -> None:
        data = {} if value is None else {"organization": value}

        response = signed_in_client.post(self.URL, data)

        assert response.status_code == 302
        assert self.working_in(signed_in_client) == alpha

    def test_it_returns_to_the_page_the_person_came_from(
        self, signed_in_client, beta
    ) -> None:
        response = signed_in_client.post(
            self.URL, {"organization": beta.pk, "next": "/account/tokens/?page=2"}
        )

        assert response["Location"] == "/account/tokens/?page=2"

    @pytest.mark.parametrize(
        "target",
        [
            "https://evil.example/",
            "//evil.example/",
            "javascript:alert(1)",
            "",
        ],
    )
    def test_an_address_off_the_site_is_ignored(
        self, signed_in_client, beta, target
    ) -> None:
        response = signed_in_client.post(
            self.URL, {"organization": beta.pk, "next": target}
        )

        assert response["Location"] == reverse("account_organizations")

    def test_an_address_on_this_host_is_followed(self, signed_in_client, beta) -> None:
        response = signed_in_client.post(
            self.URL,
            {"organization": beta.pk, "next": "http://testserver/account/tokens/"},
        )

        assert response["Location"] == "http://testserver/account/tokens/"

    def test_an_insecure_address_is_ignored_on_a_secure_request(
        self, signed_in_client, beta
    ) -> None:
        response = signed_in_client.post(
            self.URL,
            {"organization": beta.pk, "next": "http://testserver/account/tokens/"},
            secure=True,
        )

        assert response["Location"] == reverse("account_organizations")

    def test_it_is_not_cached(self, signed_in_client, beta) -> None:
        response = signed_in_client.post(self.URL, {"organization": beta.pk})

        assert "no-store" in response["Cache-Control"]
