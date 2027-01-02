# Getting started

This page takes a django-mvp project to working sign-in and sign-up pages, then points to what
else can be switched on.

## Requirements

- Python 3.12 or later.
- Django 5.2, 6.0 or 6.1.
- [django-mvp](https://github.com/django-mvp/django-mvp) 0.54 (`>=0.54.0,<0.55`). The package
  renders inside django-mvp's layout and reads its colours from django-mvp's theme.
- [django-allauth](https://allauth.org) 65.19.4 or later, below 66, for the account pages. It is
  the only authentication package supported.

## Install

```bash
pip install django-mvp-accounts "django-allauth>=65.19.4,<66"
```

Two extras turn on optional features:

| Extra | Brings in | For |
| --- | --- | --- |
| `api` | Django REST framework 3.16 or later, django-rest-knox 5 or 6 | The API tokens pages |
| `mcp` | django-mcpz 1.x | The AI assistant pages |

```bash
pip install "django-mvp-accounts[api]"
```

## Add the app

List `mvp_accounts` ahead of both `allauth` and `mvp`:

```python
INSTALLED_APPS = [
    # ...
    "mvp_accounts",
    "allauth",
    "allauth.account",
    "mvp",
]
```

The order matters. This package replaces templates that allauth and django-mvp each ship, and
Django takes a template from the first installed app that has one by that name. Listed after
either of them, this package's templates are never reached and the pages look as they did before.

The package has no models, no migrations and no settings that must be set.

## Add the URLs

Include allauth's URLs and django-mvp's:

```python
from django.urls import include, path

urlpatterns = [
    path("accounts/", include("allauth.urls")),
    path("", include("mvp.urls")),
]
```

Then set allauth up as its [quickstart](https://docs.allauth.org/en/latest/installation/quickstart.html)
describes: its middleware, authentication backends and `ACCOUNT_*` settings are yours to choose.
This package adds no system check for them and sets no default.

## Check it

Start the server and open `/accounts/login/`. The sign-in page is a centred card inside
django-mvp's layout, with the project's logo above it. After signing in, open django-mvp's Account
Center. Its sidebar has an "Account" heading with Email and Password entries, and its landing page
has a card for each.

## How it fits with django-mvp

django-mvp provides the application shell, the Account Center (the sidebar and landing page where a
person manages their own account), the user menu and the layout for entrance pages. This package
fills them:

- **Entrance pages.** Sign-in, sign-up, password reset, email verification and the second step of
  a two-factor sign-in render on an entrance layout that a project can replace. See
  [Choosing the entrance layout](../README.md#choosing-the-entrance-layout).
- **Account Center.** allauth's account management pages render inside the Account Center, and
  this package adds a menu entry and a landing-page card for each one the project has routed. See
  [What appears in the Account Center](../README.md#what-appears-in-the-account-center).
- **Emails.** allauth's emails get an HTML part on django-mvp's email layout. See
  [Emails](../README.md#emails).

The Account Center, the "Account Center" and "Log out" entries in the user menu, and the sign-out
form belong to django-mvp. Another installed app adds its own card by shipping a template named
`mvp/account/overview.html` that extends `mvp/account/overview.html` and adds to
`{% block account.cards %}` after `{{ block.super }}`.

## Turn on more

| To offer | Read |
| --- | --- |
| API tokens | [API tokens](../README.md#api-tokens) |
| Two-factor authentication and passkeys | [Two-factor authentication](../README.md#two-factor-authentication) |
| A list of signed-in devices | [Signed-in sessions](../README.md#signed-in-sessions) |
| Sign-in with GitHub, Google and others | [Signing in with other accounts](../README.md#signing-in-with-other-accounts) |
| Connecting an AI assistant | [AI assistant connections](../README.md#ai-assistant-connections) |

Every setting, tag and class is listed in the [reference](reference.md).
