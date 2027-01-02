# django-mvp-accounts

[![Tests](https://github.com/django-mvp/django-mvp-accounts/actions/workflows/tests.yml/badge.svg)](https://github.com/django-mvp/django-mvp-accounts/actions/workflows/tests.yml)
[![Build](https://github.com/django-mvp/django-mvp-accounts/actions/workflows/build.yml/badge.svg)](https://github.com/django-mvp/django-mvp-accounts/actions/workflows/build.yml)
[![Publish](https://github.com/django-mvp/django-mvp-accounts/actions/workflows/publish.yml/badge.svg)](https://github.com/django-mvp/django-mvp-accounts/actions/workflows/publish.yml)
[![Coverage](https://codecov.io/gh/django-mvp/django-mvp-accounts/branch/main/graph/badge.svg)](https://codecov.io/gh/django-mvp/django-mvp-accounts)
[![PyPI](https://img.shields.io/pypi/v/django-mvp-accounts)](https://pypi.org/project/django-mvp-accounts/)
[![Development status](https://img.shields.io/pypi/status/django-mvp-accounts)](https://pypi.org/project/django-mvp-accounts/)
[![Python](https://img.shields.io/pypi/pyversions/django-mvp-accounts)](https://pypi.org/project/django-mvp-accounts/)
[![Django](https://img.shields.io/pypi/djversions/django-mvp-accounts)](https://pypi.org/project/django-mvp-accounts/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Licence](https://img.shields.io/github/license/django-mvp/django-mvp-accounts)](https://github.com/django-mvp/django-mvp-accounts/blob/main/LICENSE)

Sign-up, sign-in, account management and API access for django-mvp projects.

It is built for [django-mvp](https://github.com/django-mvp/django-mvp) from the
third-party packages that already do each job well. It is not released yet. So far it puts django-allauth's sign-in, sign-up and
sign-out pages inside django-mvp's application shell.

## Scope & philosophy

A project built on django-mvp needs people to be able to create an account,
sign in, change their details, and get back in when they forget how. Once the
project has an API, those same people need a way to reach it: a token they can
create, see and revoke themselves. This package is where that is wired into
django-mvp, so each project does not do it again by hand.

It implements none of it. Accounts, sign-in and recovery come from an existing
Django authentication package, and API tokens come from
[Django REST framework](https://www.django-rest-framework.org) and a token
package alongside it. The package is not tied to one authentication package,
but [django-allauth](https://allauth.org) is the only one supported for now.
What this package owns is the part in between: the pages those packages render
through django-mvp's application shell, and the places they appear in its menus.
What appears depends on what the project has installed. Nothing shows up for a
package or a feature the project has not turned on.

Where a site groups people, such as a family sharing one plan or a school
with its classes, those people also need organisations: one they can create,
invite others to, manage the members of, and switch between when they belong
to more than one. Organisations come from
[django-organizations](https://github.com/bennylope/django-organizations), and
appear only in a project that installs it.

It is about access to your *own* account and to the organisations you belong
to. It does not decide what a signed-in person is allowed to do. A member's
role in an organisation (owner, admin or member) says who runs it. What anyone
may do with the project's own objects, and every other permission, group and
authorisation rule, stays the host project's. Paying for an organisation's
places belongs to
[django-mvp-payments](https://github.com/django-mvp/django-mvp-payments).
Handling people's data rights, such as producing
what a site holds about someone, belongs to
[django-mvp-compliance](https://github.com/django-mvp/django-mvp-compliance).

When two designs conflict, the one that leaves more of the work to the
integrated package wins. A feature it already has is rendered here, never
rebuilt. Adopting this package should take as little as possible, and each
integrated package is supported at its latest release wherever that can be
done.

This package supersedes
[django-accounts-center](https://github.com/django-mvp/django-accounts-center),
which will be retired once everything it provides is available here.

## Requirements

- Python 3.12 or later.
- Django 5.2, 6.0 or 6.1.
- [django-mvp](https://github.com/django-mvp/django-mvp) 0.54 (`>=0.54.0,<0.55`).

## Installation

Install the package and [django-allauth](https://allauth.org), which renders
the account pages this package restyles:

```bash
pip install django-mvp-accounts "django-allauth>=65.19.4,<66"
```

This package works with django-allauth 65.19.4 up to, but not including, 66. It
requires [django-mvp](https://github.com/django-mvp/django-mvp) as well, since
it renders inside django-mvp's layout and reads its colours from the theme
django-mvp supplies.

Add it to `INSTALLED_APPS` ahead of both `allauth` and `mvp`:

```python
INSTALLED_APPS = [
    # ...
    "mvp_accounts",
    "allauth",
    "allauth.account",
    "mvp",
]
```

The order matters. This package replaces templates that allauth and django-mvp
each ship, and Django takes a template from the first installed app that has
one by that name. Listed after either of them, this package's version is never
reached and the pages look as they did before.

Then include allauth's URLs and django-mvp's, and set allauth up as its own
[quickstart](https://docs.allauth.org/en/latest/installation/quickstart.html)
describes:

```python
from django.urls import include, path

urlpatterns = [
    path("accounts/", include("allauth.urls")),
    path("", include("mvp.urls")),
]
```

Nothing about that setup is checked or configured for you. This package adds no
system check and sets no default, so allauth's middleware, authentication
backend and settings are yours to choose.

## Guides

Each guide is under [docs/developer](docs/developer):

- [Choosing the entrance layout](docs/developer/entrance-layout.md), and what changes when sign-up is closed
- [What appears in the Account Center](docs/developer/account-center.md)
- [Organisations](docs/developer/organisations.md)
- [API tokens](docs/developer/api-tokens.md)
- [Two-factor authentication](docs/developer/two-factor-authentication.md)
- [Signed-in sessions](docs/developer/signed-in-sessions.md)
- [Signing in with other accounts](docs/developer/social-sign-in.md)
- [AI assistant connections](docs/developer/ai-assistant.md)
- [Emails](docs/developer/emails.md)

## Quickstart

Install the package and django-allauth, list `mvp_accounts` ahead of `allauth` and `mvp` in
`INSTALLED_APPS`, include allauth's URLs and open `/accounts/login/`. The steps are under
[Installation](#installation) and in [Getting started](docs/tutorial/getting-started.md).

## Public surface

Every setting, template tag, component, class, URL name, system check and overridable template is
listed in the [reference](docs/reference/index.md).

## Contributing

Standards for this repository live in
[CONSTITUTION.md](https://github.com/django-mvp/django-mvp-accounts/blob/main/CONSTITUTION.md),
and the vocabulary to use in issues and commits lives in
[CONTEXT.md](https://github.com/django-mvp/django-mvp-accounts/blob/main/CONTEXT.md).

```bash
uv sync
uv run pytest
uv run pre-commit install
```

The English translation catalogue is rebuilt from inside the package, so it
picks up the package's strings and never the demo's:

```bash
cd mvp_accounts && uv run django-admin makemessages -l en --no-obsolete
```

`demo/` is a Django project on django-mvp's application shell, for looking at
this package in a browser while working on it:

```bash
uv run python manage.py migrate
uv run python manage.py seed_demo
uv run python manage.py runserver
```

`seed_demo` creates accounts you can sign in with, all with the password `password`:
`regular.user@example.com`, `staff.user@example.com`, `super.user@example.com` and
`mfa.user@example.com`. The last one has an authenticator app and recovery codes, so
signing in ends at the second-factor step. The demo sets `MFA_TOTP_INSECURE_BYPASS_CODE`
to `123456`, so that code passes the step without a phone. That is a convenience for
this demo only: allauth refuses the setting when `DEBUG` is off, and a project of your
own should not copy it.

## Changelog

See [CHANGELOG.md](https://github.com/django-mvp/django-mvp-accounts/blob/main/CHANGELOG.md).

## License

MIT. See [LICENSE](https://github.com/django-mvp/django-mvp-accounts/blob/main/LICENSE).
