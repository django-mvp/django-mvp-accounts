"""The mirror of ``mvp_accounts/organizations/forms.py``."""

import pytest
from mvp_forms.widgets import TomSelect
from organizations.models import Organization

from mvp_accounts.organizations.forms import (
    HandoverForm,
    InviteForm,
    OrganizationForm,
    RoleForm,
)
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

    @pytest.mark.parametrize("character", ["\u202a", "\u202e", "\u2066", "\u2069"])
    def test_a_direction_control_in_the_name_is_refused_on_its_field(
        self, character
    ) -> None:
        form = OrganizationForm({"name": f"Green{character}field"})

        assert form.has_error("name", code="control_characters")

    def test_a_joiner_inside_an_emoji_sequence_is_accepted(self) -> None:
        assert OrganizationForm(
            {"name": "Makers \U0001f469\u200d\U0001f4bb"}
        ).is_valid()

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

    def test_a_member_whose_stored_address_has_capitals_is_refused(
        self, organization_roles
    ) -> None:
        roles = organization_roles
        roles.member.email = "Mixed.Case@Example.com"
        roles.member.save()
        form = InviteForm(
            {"address": "mixed.case@example.com"}, organization=roles.organization
        )

        assert form.has_error("address", code="already_member")

    def test_an_address_someone_outside_the_organisation_has_confirmed_is_accepted(
        self, organization_roles
    ) -> None:
        EmailAddressFactory(user=UserFactory(), email="elsewhere@example.com")
        form = InviteForm(
            {"address": "elsewhere@example.com"},
            organization=organization_roles.organization,
        )

        assert form.is_valid()

    def test_an_address_a_member_has_not_confirmed_is_accepted(
        self, organization_roles
    ) -> None:
        EmailAddressFactory(
            user=organization_roles.member,
            email="unconfirmed@example.com",
            primary=False,
            verified=False,
        )
        form = InviteForm(
            {"address": "unconfirmed@example.com"},
            organization=organization_roles.organization,
        )

        assert form.is_valid()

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


class TestHandoverForm:
    def test_one_field_a_tom_select_of_the_other_members(
        self, organization_roles
    ) -> None:
        roles = organization_roles
        form = HandoverForm(organization=roles.organization)

        assert list(form.fields) == ["member"]
        assert isinstance(form.fields["member"].widget, TomSelect)
        assert "mvp_forms/tomselect.js" in str(form.media)

    def test_it_offers_every_member_but_the_owner_by_name(
        self, organization_roles
    ) -> None:
        roles = organization_roles
        roles.admin.first_name, roles.admin.last_name = "Zed", "Adams"
        roles.admin.save()
        roles.member.first_name, roles.member.last_name = "Abe", "Brown"
        roles.member.save()
        form = HandoverForm(organization=roles.organization)

        offered = [choice[0] for choice in form.fields["member"].choices if choice[0]]

        assert offered == [str(roles.member.pk), str(roles.admin.pk)]
        assert form.has_members

    def test_a_member_with_a_name_is_listed_with_their_address_to_tell_them_apart(
        self, organization_roles
    ) -> None:
        roles = organization_roles
        roles.admin.first_name, roles.admin.last_name = "Zed", "Adams"
        roles.admin.save()
        form = HandoverForm(organization=roles.organization)

        labels = dict(form.fields["member"].choices)

        assert roles.admin.email in labels[str(roles.admin.pk)]
        assert labels[str(roles.member.pk)] == roles.member.email

    def test_an_organisation_of_its_owner_alone_has_nobody_to_offer(self, db) -> None:
        form = HandoverForm(organization=OrganizationFactory())

        assert not form.has_members

    def test_a_member_is_accepted_and_the_clean_value_is_their_membership(
        self, organization_roles
    ) -> None:
        roles = organization_roles
        form = HandoverForm(
            {"member": str(roles.member.pk)}, organization=roles.organization
        )

        assert form.is_valid()
        assert form.cleaned_data["member"].user == roles.member
        assert form.cleaned_data["member"].organization == roles.organization

    def test_nothing_chosen_is_refused_on_the_field(self, organization_roles) -> None:
        form = HandoverForm({}, organization=organization_roles.organization)

        assert form.has_error("member", code="required")

    def test_the_owner_is_refused_on_the_field(self, organization_roles) -> None:
        roles = organization_roles
        form = HandoverForm(
            {"member": str(roles.owner.pk)}, organization=roles.organization
        )

        assert form.has_error("member", code="invalid_choice")

    def test_a_member_of_another_organisation_is_refused_on_the_field(
        self, organization_roles
    ) -> None:
        roles = organization_roles
        stranger = UserFactory()
        OrganizationFactory().add_user(stranger)
        form = HandoverForm(
            {"member": str(stranger.pk)}, organization=roles.organization
        )

        assert form.has_error("member", code="invalid_choice")
