"""What a connected assistant may do, kept as the OAuth scope on its tokens.

django-mcpz copies an authorization code's scope onto every token issued from it,
and onto every token a refresh issues, so the scope chosen on the consent page
travels with the connection until the person changes it.
"""

from django.conf import settings
from django.urls import NoReverseMatch, reverse
from django.utils.translation import gettext_lazy as _

READ = "read"
CHANGE = "change"

SCOPES = {READ: "read", CHANGE: "read write"}

DEFAULT_WORDING = {
    "read_only": _("It can read what is in your account, and changes nothing."),
    "change": _("It can also add and change things when you ask it to."),
}


def wording(key: str) -> str:
    """The project's sentence for a choice, or the package's own."""
    custom = getattr(settings, "MVP_ACCOUNTS_ASSISTANT", {}).get("wording", {})
    return custom.get(key) or DEFAULT_WORDING[key]


def scope_for(choice: str | None) -> str:
    """The scope for the consent page's choice. Anything but Read and change reads only."""
    return SCOPES[CHANGE] if choice == CHANGE else SCOPES[READ]


def choice_for(scope: str) -> str:
    """The consent page's choice that a scope stands for."""
    return CHANGE if "write" in scope.split() else READ


def may_change(request) -> bool:
    """Whether the assistant making this MCP request may change records.

    For a tool: ``if not may_change(request): raise ToolError(refusal())``.
    """
    token = getattr(request, "mcp_token", None)
    return token is not None and choice_for(token.scope) == CHANGE


def refusal() -> str:
    """What a changing tool says when the connection is Read-only."""
    try:
        where = reverse("account_assistant")
    except NoReverseMatch:
        where = ""
    return str(
        _(
            "This assistant is connected Read-only, so it can't change anything. "
            "The person can allow changes on their AI assistant page%(where)s."
        )
        % {"where": f" ({where})" if where else ""}
    )
