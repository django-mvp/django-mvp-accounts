# django-mvp-accounts

django-mvp-accounts puts sign-up, sign-in, account management and API tokens inside a
[django-mvp](https://github.com/django-mvp/django-mvp) project. It does not implement any of
them. Accounts, sign-in and recovery come from [django-allauth](https://allauth.org), and API
tokens come from [django-rest-knox](https://github.com/jazzband/django-rest-knox). This package
draws the pages those packages render in django-mvp's application shell, and adds them to
django-mvp's Account Center menu.

What a project shows depends on what it has installed. Nothing appears for a package or a feature
the project has not turned on.

## Guides

| Guide | What it covers |
| --- | --- |
| [Getting started](tutorial/getting-started.md) | Requirements, installation, settings, URLs and how the package fits with django-mvp |
| [How the package fits with django-mvp](topics/how-it-fits-with-django-mvp.md) | What django-mvp provides and what this package adds to it |
| [Reference](reference/index.md) | Every setting, template tag, component, class, URL name, system check and overridable template |

One guide covers each feature: the [entrance layout](developer/entrance-layout.md), the
[Account Center](developer/account-center.md), [API tokens](developer/api-tokens.md),
[two-factor authentication](developer/two-factor-authentication.md),
[sessions](developer/signed-in-sessions.md), [social sign-in](developer/social-sign-in.md),
[AI assistant connections](developer/ai-assistant.md) and [emails](developer/emails.md).

## Who it is for

A developer building a Django project on django-mvp who wants people to sign up, sign in, manage
their account and, if the project has an API, create their own tokens, without writing those
pages.

## Status

The package is in alpha. The version is in `pyproject.toml` and the changes between versions are
in the [changelog](../CHANGELOG.md).
