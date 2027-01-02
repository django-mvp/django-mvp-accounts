"""The mirror of ``mvp_accounts/organizations/current.py``: the current organisation."""

import pytest
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory

from mvp_accounts.organizations.current import (
    CurrentOrganization,
    get_current_organization,
)
from tests.factories import OrganizationFactory, UserFactory

SESSION_KEY = CurrentOrganization.session_key


def request_for(user, stored=None):
    """A request from ``user`` whose session holds ``stored``, if given."""
    request = RequestFactory().get("/")
    request.user = user
    request.session = {} if stored is None else {SESSION_KEY: stored.pk}
    return request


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


@pytest.fixture
def gamma(person):
    return OrganizationFactory(name="Gamma", owner=person)


class TestCurrentOrganizationGet:
    def test_a_visitor_has_none(self, db, alpha) -> None:
        assert CurrentOrganization().get(request_for(AnonymousUser())) is None

    def test_a_person_in_none_has_none(self, person) -> None:
        assert CurrentOrganization().get(request_for(person)) is None

    def test_a_person_with_one_and_no_choice_works_in_it(self, person, alpha) -> None:
        assert CurrentOrganization().get(request_for(person)) == alpha

    def test_with_no_choice_it_is_the_first_by_name(self, person, beta, alpha) -> None:
        assert CurrentOrganization().get(request_for(person)) == alpha

    def test_a_stored_choice_the_person_still_belongs_to_is_kept(
        self, person, beta, alpha
    ) -> None:
        assert CurrentOrganization().get(request_for(person, stored=beta)) == beta

    def test_a_stored_choice_the_person_left_falls_back_to_the_first(
        self, person, beta, gamma, alpha
    ) -> None:
        stored = request_for(person, stored=beta)
        beta.remove_user(person)

        assert CurrentOrganization().get(stored) == alpha

    def test_a_stored_choice_that_was_deleted_falls_back_to_the_first(
        self, person, beta, alpha
    ) -> None:
        stored = request_for(person, stored=beta)
        beta.delete()

        assert CurrentOrganization().get(stored) == alpha

    def test_a_stored_choice_made_inactive_falls_back_to_the_first(
        self, person, beta, alpha
    ) -> None:
        stored = request_for(person, stored=beta)
        beta.is_active = False
        beta.save()

        assert CurrentOrganization().get(stored) == alpha

    def test_an_inactive_organisation_is_never_the_first(self, person, alpha) -> None:
        alpha.is_active = False
        alpha.save()

        assert CurrentOrganization().get(request_for(person)) is None

    def test_reading_stores_nothing(self, person, alpha) -> None:
        request = request_for(person)

        CurrentOrganization().get(request)

        assert request.session == {}


class TestCurrentOrganizationSet:
    def test_it_stores_an_organisation_the_person_belongs_to(
        self, person, beta, alpha
    ) -> None:
        request = request_for(person)

        CurrentOrganization().set(request, beta)

        assert CurrentOrganization().get(request) == beta

    def test_it_changes_nothing_for_one_the_person_does_not_belong_to(
        self, person, alpha
    ) -> None:
        stranger = OrganizationFactory(owner=UserFactory())
        request = request_for(person, stored=alpha)

        CurrentOrganization().set(request, stranger)

        assert request.session == {SESSION_KEY: alpha.pk}

    def test_it_changes_nothing_for_an_inactive_one(self, person, beta, alpha) -> None:
        beta.is_active = False
        beta.save()
        request = request_for(person)

        CurrentOrganization().set(request, beta)

        assert request.session == {}

    def test_it_changes_nothing_for_a_visitor(self, alpha) -> None:
        request = request_for(AnonymousUser())

        CurrentOrganization().set(request, alpha)

        assert request.session == {}


class TestGetCurrentOrganization:
    def test_it_answers_as_the_class_does(self, person, beta, alpha) -> None:
        request = request_for(person, stored=beta)

        assert get_current_organization(request) == CurrentOrganization().get(request)
        assert get_current_organization(request) == beta

    def test_it_gives_none_to_a_visitor(self, db) -> None:
        assert get_current_organization(request_for(AnonymousUser())) is None
