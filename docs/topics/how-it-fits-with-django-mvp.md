# How the package fits with django-mvp

django-mvp provides the application shell, the Account Center (the sidebar and landing page where a
person manages their own account), the user menu and the layout for entrance pages. This package
fills them:

- **Entrance pages.** Sign-in, sign-up, password reset, email verification and the second step of
  a two-factor sign-in render on an entrance layout that a project can replace. See
  [Choosing the entrance layout](../../README.md#choosing-the-entrance-layout).
- **Account Center.** allauth's account management pages render inside the Account Center, and
  this package adds a menu entry and a landing-page card for each one the project has routed. See
  [What appears in the Account Center](../../README.md#what-appears-in-the-account-center).
- **Emails.** allauth's emails get an HTML part on django-mvp's email layout. See
  [Emails](../../README.md#emails).

The Account Center, the "Account Center" and "Log out" entries in the user menu, and the sign-out
form belong to django-mvp. Another installed app adds its own card by shipping a template named
`mvp/account/overview.html` that extends `mvp/account/overview.html` and adds to
`{% block account.cards %}` after `{{ block.super }}`.
