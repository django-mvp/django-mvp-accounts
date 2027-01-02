"""Who may hold API tokens, and who may create organisations, in the demo."""


def staff_only(user) -> bool:
    """Let in staff and nobody else, so the demo shows a site that limits tokens.

    Args:
        user: The signed-in person asking.

    Returns:
        Whether the person is staff.
    """
    return user.is_staff


STUDENT_DOMAIN = "students.example.com"


def not_a_student(user) -> bool:
    """Refuse people whose address is at the students' domain.

    Args:
        user: The signed-in person asking.

    Returns:
        ``False`` when the address ends in ``@students.example.com``, ``True``
        for everyone else.
    """
    return not user.email.lower().endswith(f"@{STUDENT_DOMAIN}")
