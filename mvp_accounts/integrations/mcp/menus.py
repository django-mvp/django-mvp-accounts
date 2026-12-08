"""The Account Center's Assistant group: a standard place for a project's assistant pages.

A project adds its own pages to the group by name:

    AccountCenterMenu.get("assistant").append(MenuItem(...))
"""

from django.utils.translation import gettext_lazy as _
from flex_menu import MenuItem
from mvp.menus import AccountCenterMenu, MenuGroup

from mvp_accounts.menus import AccountEntry

AccountCenterMenu.append(
    MenuGroup(
        name="assistant",
        extra_context={"label": _("Assistant")},
        children=[
            AccountEntry(
                name="assistant_connections",
                view_name="account_assistant",
                pages=("account_assistant_disconnect",),
                extra_context={"label": _("AI assistant"), "icon": "assistant"},
            ),
        ],
    )
)
