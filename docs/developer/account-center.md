# What appears in the Account Center

With django-allauth installed, this package adds to django-mvp's Account Center:

- **Menu entries** for Email, Password, Phone number, Connected accounts, Two-factor
  authentication and Sessions, listed under an "Account" heading below its Overview entry.
- **A card for each of those pages** on the Account Center landing page: an icon, a title and a
  one-line description, with the whole card linking to the page.

Organisations and API tokens join the same entries and cards when the project has turned them
on, with or without allauth (see [Organisations](organisations.md) and [API tokens](api-tokens.md)).

A page allauth has not routed gets neither. With phone numbers turned off
(`"phone"` left out of `ACCOUNT_SIGNUP_FIELDS`), there is no Phone number entry or card.
Connected accounts appears only with the social account app (`allauth.socialaccount`)
installed, Two-factor authentication only with the multi-factor app (`allauth.mfa`)
installed, and Sessions only with the user sessions app (`allauth.usersessions`) installed.
Without allauth installed the package adds none of those and raises nothing; the API tokens
entry and card, which need nothing from allauth, are the only ones it can still add.

allauth's account management pages (email, change email, password change and set, phone
change and verification, connected accounts, sessions, and re-authentication) render in the
Account Center, inside the shell with its sidebar and messages. Pages that allauth builds on its entrance base render the same way
for a signed-in person, so re-authentication and the phone verification that follows a change are
management pages, while phone verification during sign-up stays an entrance page. The social
sign-in pages, including the confirmation a signed-in person sees when connecting another
account, always render as entrance pages.

The Account Center itself, the "Account Center" and "Log out" entries in the user menu, and
the sign-out form are django-mvp's. Another installed app can add its own card the same way:
ship a template named `mvp/account/overview.html` that extends `mvp/account/overview.html`
and adds to `{% block account.cards %}` after `{{ block.super }}`.
