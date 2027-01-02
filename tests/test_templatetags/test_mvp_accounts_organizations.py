"""The mirror of ``mvp_accounts/templatetags/mvp_accounts_organizations.py``."""

import textwrap

import pytest
from django.contrib.auth.models import AnonymousUser
from django.db import connection
from django.template import Context, Template
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext

from mvp_accounts.organizations.current import CurrentOrganization
from tests.factories import OrganizationFactory, UserFactory

SOURCE = (
    "{% load mvp_accounts_organizations %}"
    "{% organization_switcher as switcher %}"
    "{{ switcher.current.name }}|"
    "{% for organization in switcher.organizations %}"
    "{{ organization.name }},"
    "{% endfor %}|{{ switcher.may_create }}"
)


def render(request=None) -> str:
    return Template(SOURCE).render(
        Context({} if request is None else {"request": request})
    )


def request_of(user, chosen=None):
    request = RequestFactory().get("/")
    request.user = user
    request.session = (
        {} if chosen is None else {CurrentOrganization.session_key: chosen.pk}
    )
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


class TestOrganizationSwitcher:
    def test_it_gives_the_current_organisation_and_all_of_theirs_by_name(
        self, person, beta, alpha
    ) -> None:
        assert render(request_of(person)) == "Alpha|Alpha,Beta,|True"

    def test_the_current_organisation_is_the_one_they_chose(
        self, person, beta, alpha
    ) -> None:
        assert render(request_of(person, chosen=beta)) == "Beta|Alpha,Beta,|True"

    def test_an_organisation_of_someone_else_is_not_offered(
        self, person, alpha
    ) -> None:
        OrganizationFactory(name="Other")

        assert render(request_of(person)) == "Alpha|Alpha,|True"

    def test_an_inactive_organisation_is_not_offered(self, person, alpha) -> None:
        OrganizationFactory(name="Dormant", owner=person, is_active=False)

        assert render(request_of(person)) == "Alpha|Alpha,|True"

    def test_it_says_whether_the_project_lets_them_create_one(
        self, settings, person, alpha
    ) -> None:
        settings.MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS = "tests.access.staff_only"

        assert render(request_of(person)) == "Alpha|Alpha,|False"

    def test_a_person_in_none_gets_nothing(self, person) -> None:
        assert render(request_of(person)) == "||False"

    def test_a_visitor_gets_nothing(self, db, alpha) -> None:
        assert render(request_of(AnonymousUser())) == "||False"

    def test_a_page_with_no_request_gets_nothing(self) -> None:
        assert render() == "||False"

    def test_it_does_not_write_the_session(self, person, alpha) -> None:
        request = request_of(person)

        render(request)

        assert request.session == {}

    def test_a_page_that_uses_it_several_times_costs_the_queries_of_one_use(
        self, person, beta, alpha
    ) -> None:
        once = "{% load mvp_accounts_organizations %}{% organization_switcher as a %}"
        several = (
            once + "{% organization_switcher as b %}{% organization_switcher as c %}"
        )
        Template(once).render(Context({"request": request_of(person)}))  # warm
        with CaptureQueriesContext(connection) as one:
            Template(once).render(Context({"request": request_of(person)}))

        with CaptureQueriesContext(connection) as many:
            Template(several).render(Context({"request": request_of(person)}))

        assert len(many) == len(one)


SCRIPT = textwrap.dedent(
    """
    import json
    import sys

    sys.modules["organizations"] = None

    import django

    django.setup()

    from django.contrib.auth import get_user_model
    from django.core.management import call_command
    from django.template import Context, Template
    from django.test import RequestFactory

    call_command("migrate", verbosity=0)
    user = get_user_model().objects.create_user("person", password="password")
    request = RequestFactory().get("/")
    request.user = user
    request.session = {}
    source = (
        "{% load mvp_accounts_organizations %}"
        "{% organization_switcher as switcher %}"
        "{{ switcher.current }}|{{ switcher.organizations|length }}|"
        "{{ switcher.may_create }}"
    )
    print(json.dumps({
        "output": Template(source).render(Context({"request": request})),
        "imported": sorted(
            name
            for name, module in sys.modules.items()
            if module is not None and name.split(".")[0] == "organizations"
        ),
    }))
    """
)


class TestOrganizationSwitcherWithoutOrganizations:
    def test_it_gives_nothing_and_imports_nothing(self, run_in_subprocess) -> None:
        result = run_in_subprocess("tests.settings_without_organizations", SCRIPT)

        assert result == {"output": "None|0|False", "imported": []}
