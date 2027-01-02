"""The mirror of ``mvp_accounts/utils.py``."""

from mvp_accounts.utils import get_display_name
from tests.factories import UserFactory


class TestGetDisplayName:
    def test_a_person_with_a_name_is_named_by_it(self, db) -> None:
        person = UserFactory(first_name="Ada", last_name="Lovelace")

        assert get_display_name(person) == "Ada Lovelace"

    def test_a_person_without_a_name_is_named_by_their_email_address(self, db) -> None:
        person = UserFactory(email="ada@example.com")

        assert get_display_name(person) == "ada@example.com"
