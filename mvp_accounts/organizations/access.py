"""Who may create organisations, as the host project decides it.

This module reads one Django setting and imports nothing from
django-organizations, so the menu entry and the Account Center card can call it
in a project that has not installed it.
"""

from django.conf import settings
from django.utils.module_loading import import_string


def may_create_organizations(user) -> bool:
    """Say whether ``user`` may create an organisation.

    Every signed-in person may, unless the host project names a function in
    ``MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS``. That function takes the user
    and says whether they may.

    Args:
        user: The person asking, signed in or not.

    Returns:
        ``False`` for a visitor who is not signed in, without asking the host
        project's function. ``True`` when the setting is unset or ``None``.
        Otherwise the truth of the function's answer.

    Raises:
        ImportError: The setting names a path that does not import.
    """
    if not user.is_authenticated:
        return False
    path = getattr(settings, "MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS", None)
    if path is None:
        return True
    return bool(import_string(path)(user))
