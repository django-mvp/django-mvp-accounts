"""The mirror of ``mvp_accounts/organizations/urls.py``: the routes included."""

from uuid import UUID

from django.urls import URLPattern, resolve, reverse
from mvp.menus import AccountCenterMenu

from mvp_accounts.organizations import urls, views
from tests.factories import UserFactory, entry_of

# The invitation page is reached from an email, and the switch route is a POST
# that redirects, so neither belongs to the Organisations entry.
NOT_UNDER_THE_ENTRY = {"account_organization_invitation", "account_organization_switch"}

SAMPLES = {"int": 1, "uuid": UUID(int=0), "str": "x", "slug": "x"}


def get_routes() -> list[URLPattern]:
    """Every route in the package's organisation URLconf that answers a GET."""
    return [
        route
        for route in urls.urlpatterns
        if "get" in route.callback.view_class.http_method_names
    ]


def path_of(route: URLPattern) -> str:
    """Reverse ``route`` with a sample for each of its converters."""
    kwargs = {
        name: SAMPLES[type(converter).__name__.removesuffix("Converter").lower()]
        for name, converter in route.pattern.converters.items()
    }
    return reverse(route.name, kwargs=kwargs)


class TestOrganizationRoutes:
    def test_the_list_route_reaches_its_view(self) -> None:
        assert resolve(reverse("account_organizations")).func.view_class is (
            views.OrganizationsView
        )

    def test_the_routes_sit_under_the_prefix_the_project_includes_them_at(
        self,
    ) -> None:
        assert reverse("account_organizations") == "/account/organizations/"


class TestEveryPageIsUnderTheEntry:
    def test_the_entry_is_current_on_every_page_that_answers_a_get(
        self, rf, db
    ) -> None:
        user = UserFactory()
        failures = []

        for route in get_routes():
            if route.name in NOT_UNDER_THE_ENTRY:
                continue
            path = path_of(route)
            request = rf.get(path)
            request.user = user
            request.resolver_match = resolve(path)
            entry = entry_of(AccountCenterMenu.process(request), "organizations")[0]
            if not entry.selected:
                failures.append(route.name)

        assert failures == []
