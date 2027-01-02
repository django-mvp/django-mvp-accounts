"""Helpers the package's pages and emails share."""


def get_display_name(user) -> str:
    """Return how a person is named on a page or in an email.

    Args:
        user: The person.

    Returns:
        Their full name, or their email address when they have no name.
    """
    return str(user.get_full_name() or user.email)
