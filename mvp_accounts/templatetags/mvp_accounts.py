"""Template tags for this package's account pages.

Nothing here imports django-rest-knox or Django REST framework, so the Account
Center renders in a project that has neither.
"""

from django import template

from mvp_accounts.tokens.access import may_use_tokens

register = template.Library()


@register.simple_tag(takes_context=True)
def may_use_api_tokens(context) -> bool:
    """Say whether the person viewing the page may use API tokens.

    Args:
        context: The template context, which holds the request when the page
            was rendered for one.

    Returns:
        ``True`` when the host project lets this request's user hold tokens,
        and ``False`` when there is no request.
    """
    request = context.get("request")
    return request is not None and may_use_tokens(request.user)


@register.simple_tag(takes_context=True)
def sign_up_is_open(context) -> bool:
    """Say whether the project's account adapter lets visitors sign up.

    Args:
        context: The template context. Its ``request`` is the one the adapter is
            asked about; an email rendered by allauth has it too, and where it
            is missing allauth's own current request is used, and sign-up counts as open
            when there is none.

    Returns:
        What the adapter's ``is_open_for_signup`` answers for the request.
    """
    from allauth.account.adapter import get_adapter
    from allauth.core import context as allauth_context

    request = context.get("request") or allauth_context.request
    if request is None:
        return True
    return bool(get_adapter(request).is_open_for_signup(request))
