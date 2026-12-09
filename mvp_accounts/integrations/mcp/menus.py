"""The AI assistant entry in the Account Center's Integrations section.

A project adds its own pages to the section by name::

    AccountCenterMenu.append(MenuItem(...), section="integrations")
"""

from django.utils.translation import gettext_lazy as _
from mvp.menus import AccountCenterMenu

from mvp_accounts.menus import AccountEntry

AccountCenterMenu.append(
    AccountEntry(
        name="assistant_connections",
        view_name="account_assistant",
        pages=("account_assistant_disconnect",),
        extra_context={"label": _("AI assistant"), "icon": "assistant"},
    ),
    section="integrations",
)
