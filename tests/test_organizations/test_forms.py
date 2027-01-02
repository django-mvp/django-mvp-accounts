"""The mirror of ``mvp_accounts/organizations/forms.py``."""

import pytest
from organizations.models import Organization

from mvp_accounts.organizations.forms import OrganizationForm
from tests.factories import OrganizationFactory, UserFactory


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
