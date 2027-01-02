"""The entries this package adds to the Account Center's navigation."""

import pytest
from bs4 import BeautifulSoup
from django.contrib.auth.models import AnonymousUser
from django.template.loader import render_to_string
from django.urls import reverse
from mvp.menus import AccountCenterMenu

from tests.factories import AuthTokenFactory, OrganizationFactory, UserFactory

WITHOUT_PHONE = ["email*", "password1*", "password2*"]

ENTRIES = {
    "email": "account_email",
    "password": "account_change_password",
    "phone": "account_change_phone",
    "connections": "socialaccount_connections",
}


def href(name: str) -> str:
    return f'href="{reverse(name)}"'


@pytest.fixture
def account_center(signed_in_client) -> str:
    return signed_in_client.get(reverse("account-center")).content.decode()


class TestAccountCenterMenuEntries:
    @pytest.mark.parametrize("name", ENTRIES.values())
    def test_each_management_page_is_an_entry(self, account_center, name) -> None:
        assert href(name) in account_center

    def test_no_phone_entry_when_phone_numbers_are_off(
        self, signed_in_client, rebuild_urls
    ) -> None:
        with rebuild_urls(ACCOUNT_SIGNUP_FIELDS=WITHOUT_PHONE):
            page = signed_in_client.get(reverse("account-center")).content.decode()

        assert href("account_email") in page
        assert href("account_change_password") in page
        assert href("account_change_phone") not in page


class TestTwoFactorEntry:
    def test_it_links_to_the_overview(self, account_center) -> None:
        assert href("mfa_index") in account_center


class TestSessionsEntry:
    def test_it_is_an_entry(self, account_center) -> None:
        assert href("usersessions_list") in account_center


class TestApiTokensEntry:
    def test_it_is_an_entry(self, account_center) -> None:
        assert href("account_api_tokens") in account_center

    def test_it_is_the_last_entry_of_the_account_group(self) -> None:
        group = AccountCenterMenu.get("account")

        assert group.children[-1].name == "api_tokens"

    def test_there_is_none_when_the_tokens_urls_are_not_included(
        self, signed_in_client, settings
    ) -> None:
        tokens_link = href("account_api_tokens")
        settings.ROOT_URLCONF = "tests.urls_without_knox"

        page = signed_in_client.get(reverse("account-center")).content.decode()

        assert href("account_email") in page
        assert tokens_link not in page

    @pytest.mark.parametrize(
        "name", ["account_api_token_create", "account_api_token_revoke"]
    )
    def test_the_account_sidebar_stays_on_the_pages_under_it(
        self, client, sign_in, name
    ) -> None:
        signed_in_client = sign_in(client)
        token = AuthTokenFactory(user=signed_in_client.user)
        args = [token.token_key] if name.endswith("revoke") else []

        page = signed_in_client.get(reverse(name, args=args)).content.decode()

        assert href("account_email") in page


class TestApiTokensEntryForAPersonTheProjectTurnsAway:
    @pytest.fixture(autouse=True)
    def staff_only(self, settings) -> None:
        settings.MVP_ACCOUNTS_API_TOKEN_ACCESS = "tests.access.staff_only"

    def test_there_is_none_for_a_person_who_is_not_staff(self, account_center) -> None:
        assert href("account_api_tokens") not in account_center
        assert href("account_email") in account_center

    def test_there_is_one_for_a_staff_person(self, client, db) -> None:
        client.force_login(UserFactory(is_staff=True))

        page = client.get(reverse("account-center")).content.decode()

        assert href("account_api_tokens") in page


class TestOrganizationsEntry:
    def test_it_is_an_entry_and_has_a_card(self, account_center) -> None:
        cards = BeautifulSoup(account_center, "html.parser").find(
            id="account-center-cards"
        )

        assert href("account_organizations") in account_center
        assert cards.select(f'a[href="{reverse("account_organizations")}"]')

    def test_it_comes_before_api_tokens_and_api_tokens_stays_last(self) -> None:
        names = [child.name for child in AccountCenterMenu.get("account").children]

        assert names.index("organizations") == names.index("api_tokens") - 1
        assert names[-1] == "api_tokens"

    def test_the_card_comes_before_the_api_tokens_card(self, account_center) -> None:
        cards = BeautifulSoup(account_center, "html.parser").find(
            id="account-center-cards"
        )
        links = [card["href"] for card in cards.select("a[href]")]

        assert links.index(reverse("account_organizations")) == (
            links.index(reverse("account_api_tokens")) - 1
        )

    def test_there_is_neither_when_the_organisation_urls_are_not_included(
        self, signed_in_client, settings
    ) -> None:
        link = href("account_organizations")
        settings.ROOT_URLCONF = "tests.urls_without_organizations"

        page = signed_in_client.get(reverse("account-center")).content.decode()

        assert href("account_email") in page
        assert link not in page

    def test_a_visitor_is_offered_neither_the_entry_nor_the_card(self, rf, db) -> None:
        entry = next(
            child
            for child in AccountCenterMenu.get("account").children
            if child.name == "organizations"
        )
        request = rf.get("/")
        request.user = AnonymousUser()

        page = render_to_string("mvp/account/overview.html", request=request)

        assert not entry.check(request)
        assert reverse("account_organizations") not in page

    def test_a_signed_in_person_is_offered_the_entry(self, rf, db) -> None:
        entry = next(
            child
            for child in AccountCenterMenu.get("account").children
            if child.name == "organizations"
        )
        request = rf.get("/")
        request.user = UserFactory()

        assert entry.check(request)

    @pytest.mark.parametrize(
        "name",
        [
            "account_organization_create",
            "account_organization",
            "account_organization_invite",
            "account_organization_rename",
            "account_organization_member_remove",
            "account_organization_leave",
            "account_organization_handover",
            "account_organization_delete",
        ],
    )
    def test_the_account_sidebar_stays_on_every_page_under_the_organisations(
        self, signed_in_client, name
    ) -> None:
        organization = OrganizationFactory(owner=signed_in_client.user)
        member = UserFactory()
        organization.add_user(member)
        args = {
            "account_organization_create": [],
            "account_organization_member_remove": [organization.pk, member.pk],
        }.get(name, [organization.pk])

        page = signed_in_client.get(reverse(name, args=args)).content.decode()

        assert href("account_email") in page

    def test_the_account_sidebar_stays_on_the_organisations_page(
        self, signed_in_client
    ) -> None:
        page = signed_in_client.get(reverse("account_organizations")).content.decode()

        assert href("account_email") in page
