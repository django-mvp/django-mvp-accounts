"""Template tags for the organisation switcher components.

django-organizations is used only after the project is found to have installed
it, so a project without it renders the same templates and draws nothing.
"""

from django import template
from django.apps import apps

from mvp_accounts.organizations.access import may_create_organizations
from mvp_accounts.organizations.current import CurrentOrganization

register = template.Library()

REQUEST_ATTRIBUTE = "organization_switcher_answer"


@register.simple_tag(takes_context=True)
def organization_switcher(context) -> dict:
    """Give a switcher component what it draws.

    Reading stores nothing in the session. The answer is kept on the request,
    so a page that draws several switchers asks the database once.

    Args:
        context: The template context, which holds the request when the page
            was rendered for one.

    Returns:
        A dictionary with ``current``, the organisation the person works in;
        ``organizations``, their active organisations by name; and
        ``may_create``, whether the project lets them create one. ``current``
        is ``None``, ``organizations`` is empty and ``may_create`` is
        ``False`` for a visitor, for a person in no organisation, for a page
        rendered without a request and in a project that has not installed
        django-organizations.
    """
    nothing: dict = {"current": None, "organizations": [], "may_create": False}
    request = context.get("request")
    if request is None or not apps.is_installed("organizations"):
        return nothing
    kept: dict | None = getattr(request, REQUEST_ATTRIBUTE, None)
    if kept is not None:
        return kept
    chooser = CurrentOrganization()
    current = chooser.get(request)
    if current is None:
        return nothing
    answer = {
        "current": current,
        "organizations": list(chooser.get_organizations(request.user)),
        "may_create": may_create_organizations(request.user),
    }
    setattr(request, REQUEST_ATTRIBUTE, answer)
    return answer
