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

django-mvp provides the shell, the Account Center and the entrance layout, and this package fills
them. [How the package fits with django-mvp](../topics/how-it-fits-with-django-mvp.md) says what
belongs to which.

## Turn on more

| To offer | Read |
| --- | --- |
| Organisations people can create, join and switch between | [Organisations](../developer/organisations.md) |
| API tokens | [API tokens](../developer/api-tokens.md) |
| Two-factor authentication and passkeys | [Two-factor authentication](../developer/two-factor-authentication.md) |
| A list of signed-in devices | [Signed-in sessions](../developer/signed-in-sessions.md) |
| Sign-in with GitHub, Google and others | [Signing in with other accounts](../developer/social-sign-in.md) |
| Connecting an AI assistant | [AI assistant connections](../developer/ai-assistant.md) |

Every setting, tag and class is listed in the [reference](../reference/index.md).
