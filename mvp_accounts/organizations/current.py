"""The organisation a signed-in person is working in.

django-organizations is imported inside the methods, so importing this module
works in a project that has not installed it.
"""

from django.db.models import QuerySet
from django.http import HttpRequest


class CurrentOrganization:
    """Read and change which organisation a person is working in.

    The choice lasts for the browser session. Until one is made, and whenever
    the chosen organisation is no longer the person's or no longer active, the
    person works in their first organisation by name.

    Attributes:
        session_key: The session key that holds the chosen organisation's
            primary key.
    """

    session_key = "mvp_accounts_organization"

    def get_organizations(self, user) -> QuerySet:
        """Return the person's active organisations, by name.

        Args:
            user: The signed-in person.

        Returns:
            The active organisations the person belongs to.
        """
        from organizations.models import Organization

        organizations: QuerySet = Organization.active.get_for_user(user).order_by(
            "name", "pk"
        )
        return organizations

    def get(self, request: HttpRequest):
        """Return the organisation the person is working in, or ``None``.

        Reading stores nothing in the session.

        Args:
            request: The request, with the signed-in person and their session.

        Returns:
            The chosen organisation while the person belongs to it and it is
            active, otherwise the person's first active organisation by name.
            ``None`` for a visitor who is not signed in and for a person who
            belongs to none.
        """
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return None
        organizations = self.get_organizations(user)
        stored = request.session.get(self.session_key)
        if stored is not None:
            chosen = organizations.filter(pk=stored).first()
            if chosen is not None:
                return chosen
        return organizations.first()

    def set(self, request: HttpRequest, organization) -> None:
        """Choose the organisation the person works in from now on.

        A person who is not a member of an active ``organization``, and a
        visitor, change nothing.

        Args:
            request: The request, with the signed-in person and their session.
            organization: The organisation to work in.
        """
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return
        if self.get_organizations(user).filter(pk=organization.pk).exists():
            request.session[self.session_key] = organization.pk


def get_current_organization(request: HttpRequest):
    """Return the organisation the signed-in person is working in.

    A view of the host project calls this to scope what it shows.

    Args:
        request: The request being handled.

    Returns:
        The organisation, or ``None`` for a visitor who is not signed in and
        for a person who belongs to none.
    """
    return CurrentOrganization().get(request)
