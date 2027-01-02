"""The mirror of ``mvp_accounts/organizations/forms.py``."""

import pytest
from organizations.models import Organization

from mvp_accounts.organizations.forms import InviteForm, OrganizationForm, RoleForm
from tests.factories import EmailAddressFactory, OrganizationFactory, UserFactory


class TestOrganizationForm:
    def test_a_name_is_all_it_asks_for(self) -> None:
        assert list(OrganizationForm().fields) == ["name"]

    def test_a_missing_name_is_refused_on_its_field(self) -> None:
        form = OrganizationForm({"name": "   "})

        assert form.has_error("name", code="required")

    def test_a_name_longer_than_the_model_allows_is_refused_on_its_field(self) -> None:
        longest = Organization._meta.get_field("name").max_length

        assert OrganizationForm({"name": "a" * longest}).is_valid()
        assert OrganizationForm({"name": "a" * (longest + 1)}).has_error(
            "name", code="max_length"
        )

    @pytest.mark.parametrize("character", ["\n", "\t", "\x7f", "\u0085"])
    def test_a_control_character_in_the_name_is_refused_on_its_field(
        self, character
    ) -> None:
        form = OrganizationForm({"name": f"Green{character}field"})

        assert form.has_error("name", code="control_characters")

    def test_the_name_is_trimmed(self) -> None:
        form = OrganizationForm({"name": "  Greenfield  "})

        assert form.is_valid()
        assert form.cleaned_data["name"] == "Greenfield"


class TestOrganizationFormCreate:
    def test_it_makes_the_person_the_owner_and_an_admin(self, db) -> None:
        person = UserFactory()
        form = OrganizationForm({"name": "Greenfield"})
        assert form.is_valid()

        organization = form.create(person)

        assert organization.name == "Greenfield"
        assert organization.is_owner(person)
        assert organization.is_admin(person)
        assert organization.users.count() == 1

    def test_names_need_not_be_unique(self, db) -> None:
        OrganizationFactory(name="Greenfield")
        form = OrganizationForm({"name": "Greenfield"})
        assert form.is_valid()

        form.create(UserFactory())

        assert Organization.objects.filter(name="Greenfield").count() == 2


class TestInviteForm:
    def test_an_address_is_all_it_asks_for(self, organization_roles) -> None:
        form = InviteForm(organization=organization_roles.organization)

        assert list(form.fields) == ["address"]

    @pytest.mark.parametrize(
        ("data", "code"),
        [({}, "required"), ({"address": "not an address"}, "invalid")],
    )
    def test_a_missing_or_malformed_address_is_refused_on_its_field(
        self, organization_roles, data, code
    ) -> None:
        form = InviteForm(data, organization=organization_roles.organization)

        assert form.has_error("address", code=code)

    def test_the_address_is_trimmed_and_lower_cased(self, organization_roles) -> None:
        form = InviteForm(
            {"address": "  New@Example.COM "},
            organization=organization_roles.organization,
        )

        assert form.is_valid()
        assert form.cleaned_data["address"] == "new@example.com"

    def test_an_address_of_someone_who_is_not_a_member_is_accepted(
        self, organization_roles
    ) -> None:
        UserFactory(email="elsewhere@example.com")
        form = InviteForm(
            {"address": "elsewhere@example.com"},
            organization=organization_roles.organization,
        )

        assert form.is_valid()

    def test_a_members_account_address_is_refused_whatever_its_case(
        self, organization_roles
    ) -> None:
        form = InviteForm(
            {"address": organization_roles.member.email.upper()},
            organization=organization_roles.organization,
        )

        assert form.has_error("address", code="already_member")

    def test_a_members_other_address_is_refused(self, organization_roles) -> None:
        EmailAddressFactory(
            user=organization_roles.member, email="Second@Example.com", primary=False
        )
        form = InviteForm(
            {"address": "second@example.com"},
            organization=organization_roles.organization,
        )

        assert form.has_error("address", code="already_member")

    def test_the_address_of_a_member_of_another_organisation_is_accepted(
        self, organization_roles
    ) -> None:
        other = OrganizationFactory()
        form = InviteForm(
            {"address": other.owner.organization_user.user.email},
            organization=organization_roles.organization,
        )

        assert form.is_valid()


class TestRoleForm:
    def test_a_role_is_all_it_asks_for(self) -> None:
        assert list(RoleForm().fields) == ["role"]

    @pytest.mark.parametrize("role", ["admin", "member"])
    def test_an_admin_or_a_member_is_accepted(self, role) -> None:
        form = RoleForm({"role": role})

        assert form.is_valid()
        assert form.cleaned_data["role"] == role

    @pytest.mark.parametrize(
        ("data", "code"),
        [({}, "required"), ({"role": "owner"}, "invalid_choice")],
    )
    def test_a_missing_role_and_the_owners_are_refused_on_the_field(
        self, data, code
    ) -> None:
        assert RoleForm(data).has_error("role", code=code)
