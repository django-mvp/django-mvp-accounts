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
- [django-mvp](https://github.com/django-mvp/django-mvp) 0.34.0 or later.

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

## Choosing the entrance layout

The pages a visitor sees before signing in are drawn in a centred card. To draw them another way,
add one template to your project, `mvp_accounts/entrance/base.html`, and wrap the page's pieces in
the component you want:

```html
{% extends "mvp_accounts/entrance/layout.html" %}
{% load static %}

{% block head %}
  {{ block.super }}
  <link rel="stylesheet" href="{% static 'css/daisy-cotton-ext.css' %}" />
{% endblock head %}

{% block layout %}
  <c-sign-in.split reverse>
    <c-slot name="background"><c-background.grid /></c-slot>
    <c-slot name="aside">
      <p>Every release, and who shipped it.</p>
    </c-slot>
    {{ block.super }}
  </c-sign-in.split>
{% endblock layout %}
```

That example uses the split sign-in page from
[daisy-cotton-ext](https://github.com/django-mvp/daisy-cotton-ext), which has several sign-in and
sign-up layouts made for this. This package does not install it. Add `daisy-cotton-ext` to your
project, list `daisy_cotton_ext` in `INSTALLED_APPS` after `mvp`, and link its stylesheet as shown.
Every attribute and slot a layout documents works as written, because the tag is yours.

`{{ block.super }}` is the page. It hands the component these pieces, each as a slot:

| Slot | What it holds |
|---|---|
| `logo` | Your brand logo, linking home |
| `title` | The page's heading, on the sign-in and sign-up pages |
| `providers` | The buttons that skip the form: a passkey, an emailed code, each social provider |
| default | The form. On every page but sign-in and sign-up, the whole page |
| `footer` | The link across to the other page, on the sign-in and sign-up pages |

The logo is django-mvp's `<c-mvp.brand.logo>`, so it is the one your project already declares. To
draw a different mark on these pages, fill the block in the same template:

```html
{% block logo %}
  <a href="/"><img src="{% static 'brand/mark-on-dark.svg' %}" alt="Northwind" /></a>
{% endblock logo %}
```

Three things to know:

- **The pieces have to be wrapped in a Cotton component.** Plain HTML around `{{ block.super }}`
  raises an error, because a slot needs a component to belong to. For a layout of your own, write a
  component that draws `{{ logo }}`, `{{ title }}`, `{{ providers }}`, `{{ slot }}` and
  `{{ footer }}`, and wrap that.
- **One layout covers every entrance page**, including password reset, email verification and the
  second step of a two-factor sign-in.
- **A layout with a page heading of its own**, such as `<c-sign-up.pitch>`, gives the pages other
  than sign-in and sign-up two top-level headings, because those pages bring their own.

### When sign-up is closed

When your account adapter's `is_open_for_signup(request)` returns `False`, nothing this package draws
offers sign-up: the sign-in page leaves out its "No account yet? Create one" footer, and the email
sent to an address with no account leaves out its sign-up button and link, in both its HTML and its plain-text part. The closed sign-up page ends with "Already have an account? Sign in", as the sign-up page does, in the `footer`
slot.

A template of your own asks the same question with the `sign_up_is_open` tag from `mvp_accounts`,
which returns what the adapter answers for the request:

```html
{% load mvp_accounts %}
{% sign_up_is_open as sign_up_open %}
{% if sign_up_open %}<a href="{{ signup_url }}">Create an account</a>{% endif %}
```

## What appears in the Account Center

With django-allauth installed, this package adds to django-mvp's Account Center:

- **Menu entries** for Email, Password, Phone number, Connected accounts, Two-factor
  authentication and Sessions, listed under an "Account" heading below its Overview entry.
  Organisations and API tokens join them when the project has turned them on.
- **A card for each of those pages** on the Account Center landing page: an icon, a title and a
  one-line description, with the whole card linking to the page.

API tokens join the same entries and cards when the project has turned them on, with or
without allauth (see [API tokens](#api-tokens)).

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

## API tokens

A person can see and manage their own API tokens in the Account Center when the project uses
[django-rest-knox](https://github.com/jazzband/django-rest-knox), which keeps the tokens but ships
no pages for them. This package adds the pages, an "API tokens" entry under the "Account" heading
and an "API tokens" card on the landing page. Every signed-in person may use them unless the
project says otherwise (see [Who may hold tokens](#who-may-hold-tokens)), and a visitor is sent to
sign in.

Nothing is on until the project turns it on:

1. Install the `api` extra, which brings in Django REST framework 3.16 or later and
   django-rest-knox 5:

   ```bash
   pip install "django-mvp-accounts[api]"
   ```

2. Add both to `INSTALLED_APPS` and run `migrate`, which creates knox's token table:

   ```python
   INSTALLED_APPS = [
       # ...
       "rest_framework",
       "knox",
   ]
   ```

3. Include the pages' routes at an address of your choice, as the demo does:

   ```python
   urlpatterns = [
       # ...
       path("account/tokens/", include("mvp_accounts.tokens.urls")),
       path("", include("mvp.urls")),
   ]
   ```

4. Make your API accept the tokens, in your own settings, as
   [knox documents](https://jazzband.co/projects/django-rest-knox):

   ```python
   REST_FRAMEWORK = {
       "DEFAULT_AUTHENTICATION_CLASSES": ["knox.auth.TokenAuthentication"],
   }
   ```

The routes are served by `TokensView`, `CreateTokenView` and `RevokeTokenView` in
`mvp_accounts.tokens.views`, which share `TokenPageMixin`. Include the routes as above rather
than the views, so that the pages and their names stay together.

None of that is checked or configured for you: the package adds no system check and sets no
default, so a missing route or setting shows as the entry and card not appearing, or as tokens
your API does not accept. The package adds no model and no migration of its own.

The entry and the card are drawn only where the tokens routes resolve. A project that has not
installed django-rest-knox or Django REST framework, or has not included the routes, gets neither,
and the rest of the package works as before.

### Creating a token

The create page asks for a lifetime: 7 days, 30 days, 90 days, 1 year or never, with 30 days
selected. The lifetime is the token's expiry, and "never" stores none. The list is fixed in the
package. The page's form is `CreateTokenForm` in `mvp_accounts.tokens.forms`: its `lifetime`
field holds the choice, and `get_expiry()` turns a valid choice into a `timedelta`, or `None`
for "never".

Where allauth is installed, a person who has not signed in recently confirms who they are before
the create page opens, through allauth's re-authentication step, as they do before adding a second
factor. If that comes up after they submit the form, the token they asked for is created once they
confirm. The window is allauth's `ACCOUNT_REAUTHENTICATION_TIMEOUT`, five minutes by default.
Revoking a token asks for nothing. Without allauth the create page has no such step.

A new token is shown once. The page the person returns to after creating it holds the complete
value, and no later page does: the package stores nothing but what django-rest-knox keeps, which
is a digest and the token's first characters. A person who loses a token revokes it and creates
another. The value travels from the create page to the tokens page in a signed cookie that lasts a
minute, is sent only to the tokens pages and is deleted as the page shows it. Tokens carry no name
and no last-used time.

Two of knox's settings matter here:

- `TOKEN_TTL` is the lifetime of the tokens knox's own views create. The create page passes the
  chosen lifetime instead. With knox's `AUTO_REFRESH` on, each use of a token that has an expiry
  moves that expiry to `TOKEN_TTL` from then, capped by `AUTO_REFRESH_MAX_TTL`, whatever lifetime
  the person chose. A token that never expires is not touched.
- `TOKEN_LIMIT_PER_USER` is the number of working tokens a person may hold, and the pages honour
  it: at the limit the create page creates nothing and returns to the tokens page with a message,
  and the tokens page stops offering to create one. A token that has expired does not count, and
  one with no expiry does. The count is taken just before a token is created, so two requests
  sent at the same moment can both pass it, as they can in knox's own sign-in view. knox sets no
  limit by default, so a project should set one:

  ```python
  REST_KNOX = {
      "TOKEN_LIMIT_PER_USER": 5,
  }
  ```

A request carries the token in the `Authorization` header, as `Authorization: Token <token>`.
The word before the token is knox's `AUTH_HEADER_PREFIX`, and the page shows the one your project
uses. The demo answers at `/api/whoami/` with the email of the person the token belongs to.

### Revoking a token

Each row of the tokens page links to a page that shows the token and asks before revoking it.
Confirming deletes that one token and returns to the tokens page; anything that still presents
it is refused from that moment, and nothing brings it back. Cancelling changes nothing, and
neither does opening the page. A token that is already gone, has expired or belongs to someone
else gets the same reply: a message that it no longer exists.

Changing a password does not revoke a person's tokens, so a person who suspects a leak should
revoke them here as well. knox's own sign-out-everywhere endpoint, `LogoutAllView`, deletes all
of a person's tokens at once; the pages in this package revoke one at a time.

### Who may hold tokens

Some sites give API access to a few people, such as staff. Set
`MVP_ACCOUNTS_API_TOKEN_ACCESS` to the dotted path of a function that takes the signed-in person
and says whether they may hold tokens:

```python
# settings.py
MVP_ACCOUNTS_API_TOKEN_ACCESS = "myproject.access.staff_only"
```

```python
# myproject/access.py
def staff_only(user):
    return user.is_staff
```

Left unset, or set to `None`, every signed-in person may. A visitor who is not signed in never
may, and your function is not called for one. Whatever your function returns is read as true or
false.

One answer decides everything. For a person it says no to, the tokens, create and revoke pages
reply with 403 Forbidden, to a GET or a POST, so nothing is created or deleted, and the Account
Center shows neither the "API tokens" entry nor the card. The demo sets the setting to
`demo.access.staff_only`.

The setting is read in one place, `may_use_tokens(user)` in `mvp_accounts.tokens.access`. The
pages call it, and so do the menu entry and the `may_use_api_tokens` template tag the card
uses. A project that adds its own page for tokens can call it too.

The setting is not checked for you: a path that does not import raises `ImportError` the first
time a page, the entry or the card asks.

It decides who sees the pages and nothing more. It does not revoke tokens a person already
holds, and it is not consulted when a token is used, because this package checks no API request.
A project that needs either deletes those tokens itself or checks in its own API.

## Two-factor authentication

To offer two-factor authentication, install allauth's multi-factor app with its `mfa`
extra (`pip install "django-allauth[mfa]"`), add `allauth.mfa` to `INSTALLED_APPS`, and run
`migrate`. Which factors are on is your choice, through allauth's own settings:
`MFA_SUPPORTED_TYPES` (authenticator app, recovery codes and security keys),
`MFA_PASSKEY_LOGIN_ENABLED`, `MFA_TRUST_ENABLED` and the rest. This package sets none of
them and checks none of them.

Once `allauth.mfa` is installed, its pages render in django-mvp's shell:

- The two-factor overview, activating and deactivating the authenticator app, and viewing,
  downloading and generating recovery codes are management pages in the Account Center, with
  the Two-factor authentication entry and card described above.
- A page with no factor it can offer leaves that factor out. With `"totp"` missing from
  `MFA_SUPPORTED_TYPES`, nothing on the overview offers the authenticator app.
- With `"webauthn"` in `MFA_SUPPORTED_TYPES`, the security-key pages (the list, adding,
  renaming and removing a key, and re-authenticating with one) are management pages too. The
  list also needs `django.contrib.humanize` in `INSTALLED_APPS`, which allauth's page loads.
- Signing in with a passkey (`MFA_PASSKEY_LOGIN_ENABLED`) adds a "Sign in with a passkey" button
  to the sign-in page. Creating an account with a passkey (`MFA_PASSKEY_SIGNUP_ENABLED`) adds
  its own sign-up page and a page to create the passkey. allauth refuses to start with it unless
  `webauthn` is in `MFA_SUPPORTED_TYPES`, `ACCOUNT_EMAIL_VERIFICATION = "mandatory"`,
  `ACCOUNT_EMAIL_VERIFICATION_BY_CODE_ENABLED = True` and `ACCOUNT_SIGNUP_FIELDS` requires
  `email*`. All four are your project's settings, and the demo leaves passkey sign-up off. Sign-in and sign-up pages are entrance pages. Every
  page keeps the ids and data attributes allauth's JavaScript looks for.
- The QR code is always drawn dark on white, in every theme, because a scanner cannot read
  it from a dark background.
- Security keys and passkeys work only over HTTPS or on `localhost`. On any other address the
  browser refuses them, whatever this package renders.

Without `allauth.mfa` installed, the Account Center has no Two-factor authentication entry or
card, and nothing else changes.

## Signed-in sessions

allauth's sessions page lists the browsers and devices a person is signed in from,
and it renders in the Account Center like the other management pages. This
package adds a Sessions entry and card for it, and draws its table with
django-mvp's table class inside a wrapper that scrolls sideways on a narrow
screen. To turn the page on, install allauth's user sessions app, its
middleware and `django.contrib.humanize`, which allauth's page loads its date
filters from, as
[allauth documents](https://docs.allauth.org/en/latest/usersessions/index.html):

```python
INSTALLED_APPS = [
    # ...
    "allauth.usersessions",
    "django.contrib.humanize",
]

MIDDLEWARE = [
    # ...
    "allauth.account.middleware.AccountMiddleware",
    "allauth.usersessions.middleware.UserSessionsMiddleware",
]
```

Set `USERSESSIONS_TRACK_ACTIVITY = True` to add a "Last seen at" column. The
package leaves the setting to the project.

Only sessions allauth has recorded are listed. A browser that was already signed
in before the app was installed appears after its next sign-in, or after its
next request when activity tracking is on. The page offers one action: signing
out every session except the current one, without asking first, as allauth's
does. Signing out one chosen session is not offered, because allauth does not
offer it.

Without the user sessions app the Account Center has no Sessions entry or card,
and nothing else changes.

## Signing in with other accounts

To offer sign-in with GitHub, Google or another provider, install
`allauth.socialaccount` and each provider's app, and configure them as
[allauth documents](https://docs.allauth.org/en/latest/socialaccount/index.html).
Nothing about that is checked or configured for you.

The social sign-in pages render as django-mvp entrance pages, like the rest of
allauth's sign-in pages. The sign-in and sign-up pages show one button for each
provider allauth lists, with the provider's name as its text.

Each button's icon is named after allauth's provider id (`github`, `google`),
so the project's [django-easy-icons](https://github.com/django-mvp/django-easy-icons)
setup needs an icon under each id of a provider it configures:

```python
EASY_ICONS = {
    "default": {
        # ...
        "icons": {
            "google": "bi bi-google",
        },
    },
}
```

What a missing icon does is django-easy-icons' decision. `EASY_ICONS_FAIL_SILENTLY`
defaults to the value of `DEBUG`, so with `DEBUG` off a missing icon raises and
breaks the sign-in and sign-up pages, and with it on (or the setting turned on) the
button shows its name alone. This package ships no provider icons and checks for none.
The OpenID buttons, one for each brand, all use the `openid` icon.

## AI assistant connections

A project that serves an MCP server with [django-mcpz](https://github.com/django-mvp/django-mcpz)
can let people connect their own AI assistant to it. This package adds an "AI assistant" page to
the Account Center, under the "Integrations" heading, and draws it in the project's own look.
Nothing changes for a project that does not turn it on.

To turn it on, install the `mcp` extra:

```bash
pip install "django-mvp-accounts[mcp]"
```

Add the app to `INSTALLED_APPS` ahead of `django_mcpz.oauth`, and include its URLs where the
Account Center lives:

```python
INSTALLED_APPS = [
    # ...
    "mvp_accounts",
    "mvp_accounts.integrations.mcp",
    "django_mcpz",
    "django_mcpz.oauth",
]

urlpatterns = [
    # ...
    path("account/assistant/", include("mvp_accounts.integrations.mcp.urls")),
]
```

The `account_assistant` route is the page itself, served by `AssistantView` to a signed-in
person. Anyone else is sent to sign in. Leave the URLs out and the Account Center simply has no
entry for it.

The `account_assistant_disconnect` route, `<pk>/disconnect/`, is served by `DisconnectView`. A
GET asks the person to confirm, and a POST disconnects the assistant and returns to the AI
assistant page with a success message. A connection that is not the signed-in person's, or does not
exist, is a 404.

The app looks for your MCP server by the URL name it is routed under, `mcp` unless you say
otherwise. Set `MVP_ACCOUNTS_MCP_ENDPOINT`, which `servers.ConfiguredServer.endpoint_name()` reads, when your
server has another name:

```python
MVP_ACCOUNTS_MCP_ENDPOINT = "assistant-server"
```

`manage.py check` warns when no URL has that name (`mvp_accounts_mcp.W001`), when the URL it names
is not an MCP server (`mvp_accounts_mcp.W002`), and when `django_mcpz.oauth` comes before
`mvp_accounts.integrations.mcp` in `INSTALLED_APPS` (`mvp_accounts_mcp.W003`), which would draw
django-mcpz's unstyled consent page instead of this one.

The page also has a "Connect an assistant" card. It gives the server's absolute address in a
read-only field with a copy button, the steps to add it, and instructions for Claude, ChatGPT and
command-line tools such as Claude Code, whose command adds the address. The card names the server
by its title, or by its name when it has no title. It appears only when the setting names a URL that
reverses, and the rest of the page is unchanged without it.

`mvp_accounts.integrations.mcp.servers.ConfiguredServer` is the server the setting names. Its
`details(request)` method returns the absolute `server_url` and the `server_title` the card shows,
or an empty dict when the setting names no URL.

The AI assistant page has a "What can my assistant do?" card, and the consent page has a collapsed
"What the assistant will be able to do" section. Each lists the server's tools, marked "Reads only"
or "Makes changes", with the tool's title and description. People read those words, so write each
tool's title and description for them. A tool with no title is named from its tool name. The lists
are drawn by the `<c-mvp_accounts.assistant.tools>` component from the `assistant_tools` tag, which
takes the consent page's `resource` or nothing, and which needs the request context processor.
`ConfiguredServer.tools(request, resource="")` returns the same list from code.

The list is what the server tells an assistant, asked for on behalf of the signed-in person. It is
shown only for a server whose access check the person's approval satisfies: one whose `auth` is
django-mcpz's `oauth_auth`, or `public`. For a server with any other `auth` the pages list no tools,
because the check they would skip is one the assistant's token may not pass, and a debug message
says so. This holds for the consent page, where the server comes from the request's `resource`
parameter, as much as for the AI assistant page.

For a server that is listed, `oauth_auth` is not applied to the listing, and there is no
`request.mcp_token`. Each tool's permission check runs against `request.user` and nothing else: the
listing request has no session and none of the attributes your middleware sets, so a permission
that reads one of them, such as the current organisation, or the token, leaves the whole list out.
A rule that should hide a tool belongs in that tool's permission, written in terms of the person.
No token is issued and nothing is written to django-mcpz's tables.

The page reads the signed-in person from the request, so `django.template.context_processors.request`
must be in your template engine's `context_processors`. django-mvp's own setup already has it.

The pages draw five icon names, which you map to your icon pack in `EASY_ICONS`. `warning` and
`copy` are names the package and django-mvp already document, so they need nothing more:

| Name | Where it is drawn |
|---|---|
| `assistant` | The Account Center entry, the connected assistants card, its empty state and the consent page |
| `plug` | The card that says how to connect an assistant |
| `tools` | The card that says what a connected assistant can do |
| `local-agent` | The badge on a program running on the person's own computer |
| `disconnect` | The Disconnect action on each connected assistant and on its confirmation page |

```python
EASY_ICONS = {
    "default": {
        # ...
        "icons": {
            "assistant": "bi bi-stars",
            "plug": "bi bi-plug",
            "tools": "bi bi-tools",
            "local-agent": "bi bi-terminal",
            "disconnect": "bi bi-plug",
        },
    },
}
```

An assistant counts as connected while the person holds a token from it that has not been revoked
or expired. A connection shows when it was connected, which is when the earliest approval that
still stands behind one of those tokens was completed (when no approval remains, the time the
earliest of the tokens was issued), and when it was last active. django-mcpz does not record each time a token is used, so "last active"
is when the person's newest token from that assistant was issued, which is when the assistant last
signed in or refreshed. It can be later than the assistant's last request and never earlier.

`mvp_accounts.integrations.mcp.connections.Connection` is one connected assistant.
`Connection.for_user(user)` returns the person's connections, newest first, and
`Connection.get(user, pk)` returns the one to the client with that key, or `None`. A connection has
the `client`, its `name` (the host it returns to when it gave none), `kind`, `publisher`,
`redirect_hosts`, `connected_at` and `last_active_at`. A client counts when the person holds an
unrevoked, unexpired access token from it, or an unrevoked, unused, unexpired refresh token. It is
found from those tokens, so it is still listed, and can still be disconnected, after something
else deletes the authorization code it was issued from.
`connection.disconnect()` revokes, in one transaction, every access and refresh token the client
holds for that person, and expires any approval of the person's that the assistant has not yet
exchanged, so it cannot be swapped for tokens afterwards. A token that was already revoked keeps
its first time, tokens and approvals of other clients and of other people are not touched, and
nothing else is written. The assistant's next request is refused and its refresh token can no
longer be exchanged.

The page lists each connection as a row, drawn by the `<c-mvp_accounts.assistant.connection>`
component, which takes the connection as `:connection`. Its slots are `badges`, for more badges
after the name, `details`, for more facts on the row's last line, and `actions`, for more actions
before Disconnect. What you put in the component without a slot goes under the row's facts. Pass
`plain` to draw the row without its actions. "Connected" shows the date and time the assistant connected and "Active" shows Django's time since
display, `timesince`. The full moment is in each `<time>` element's `datetime` attribute. The badge
button's accessible name is "About <name>'s connection".

To add to every row, override `mvp_accounts/assistant/connection.html` in your project and extend
it, as shown under "Extend the AI assistant pages" below.

The app also draws django-mcpz's consent page and its error page on your entrance layout, so a
person who is sent to approve an assistant sees a page like the sign-in page. The consent page names
the assistant, where its name comes from (published by its own site, a program on the person's
computer, or a name the assistant gave itself) and the address the browser goes back to. An assistant
whose name a website published is drawn in a neutral colour with no mark of approval, because anyone
who owns a domain can publish any name; every assistant that is not a local program comes with a
warning to allow access only if the person started the request. The page shows the scope the
assistant asked for when it sent one, and a "Not you? Sign out" button that signs the person out and
brings them back to the same request. It posts the person's choice to django-mcpz, which handles it.
The error page links to the AI assistant page.

`mvp_accounts.integrations.mcp.clients.ClientKind` decides where an assistant's name comes from, and
the consent page and each connection's row read the same answer. `ClientKind.of(client,
redirect_hosts)` returns `PUBLISHED` for a client whose ID is the address of a document its own site
publishes, `LOCAL` for one that registered itself and returns only to hosts django-mcpz counts as
local (`localhost`, `127.0.0.1`, `::1`), and `SELF_REGISTERED` for any other. A client with no
redirect host is self-registered. `ClientKind.publisher(client)` returns the host that serves a
published client's document.

A project that offers a choice of access fills the `consent.access` block, which sits inside the
form. Whatever the block holds is posted with the Allow and Don't allow buttons, and your server
decides what to do with it. The example is under "Extend the AI assistant pages" below.

### Extend the AI assistant pages

Each example below is the one the package's tests run against a project of their own.

#### Add to every connection row

Override `mvp_accounts/assistant/connection.html` in your project and extend it. The blocks are
`connection.badges`, `connection.details`, `connection.actions` and `connection.extra`. They fill
the row component's `badges`, `details` and `actions` slots and its default slot. Disconnect stays
on every row, after what you add to `connection.actions`.

```django
{% extends "mvp_accounts/assistant/connection.html" %}
{% block connection.badges %}<span data-project-badge>Read-only</span>{% endblock connection.badges %}
{% block connection.details %}<span data-project-detail>Region: EU</span>{% endblock connection.details %}
{% block connection.actions %}<a href="/support/" data-project-action>Report a problem</a>{% endblock connection.actions %}
{% block connection.extra %}<p data-project-extra>Ask your administrator for help.</p>{% endblock connection.extra %}
```

#### Use the connection row on your own page

The row is the `<c-mvp_accounts.assistant.connection>` component, which takes the connection as
`:connection`. Fill its slots. Pass `plain` to leave out the actions, Disconnect and the `actions`
slot with them:

```django
<c-mvp_accounts.assistant.connection :connection="connection">
  <c-slot name="badges"><span data-project-badge>Read-only</span></c-slot>
  <c-slot name="details"><span data-project-detail>Region: EU</span></c-slot>
  <c-slot name="actions"><a href="/support/" data-project-action>Report a problem</a></c-slot>
  <p data-project-extra>Ask your administrator for help.</p>
</c-mvp_accounts.assistant.connection>
```

#### Add a choice to the consent page

Extend django-mcpz's consent page in your own `templates/django_mcpz/oauth/authorize.html` and fill
`consent.access`, which is inside the form:

```django
{% extends "django_mcpz/oauth/authorize.html" %}
{% block consent.access %}
  <select name="level" data-project-access>
    <option value="read">Read only</option>
    <option value="write">Read and write</option>
  </select>
{% endblock consent.access %}
```

django-mcpz's authorize view reads only the `decision` field and ignores every other field in the
form. The `level` field above is therefore not access control. A project that offers a choice must
read the field in its own view, placed in front of django-mcpz's authorize URL, and enforce the
choice in its own tool permissions.

#### Add a page to the Integrations section

Append your own entry to the Account Center's menu, in the section the AI assistant entry is in:

```python
from mvp.menus import AccountCenterMenu

from mvp_accounts.menus import AccountEntry

AccountCenterMenu.append(
    AccountEntry(
        name="project_page",
        view_name="project-page",
        extra_context={"label": "Project page", "icon": "assistant"},
    ),
    section="integrations",
)
```

Without django-mcpz installed, and without the app in `INSTALLED_APPS`, the package imports, the
Account Center renders and nothing about assistants appears.

## Organisations

An organisation is a group of people with one owner, some admins and the rest members.
django-organizations keeps them; this package draws its pages in the Account Center.
A project that does not turn organisations on is unchanged.

To turn them on, install the extra, add django-organizations to `INSTALLED_APPS`, migrate and
include the package's routes:

```console
pip install "django-mvp-accounts[organizations]"
```

```python
# settings.py
INSTALLED_APPS = [
    # ...
    "organizations",
]
```

```python
# urls.py
urlpatterns = [
    # ...
    path("account/organizations/", include("mvp_accounts.organizations.urls")),
]
```

The Account Center then has an Organisations entry and card, and a project without
django-organizations, or one that has not included the routes, has neither. They lead to the
page `OrganizationsView` draws, routed as `account_organizations`, which lists the organisations
the signed-in person belongs to with their role and member count, and is reached through the
Account Center with or without django-allauth installed. A visitor who is not signed in is sent
to sign in.

### Read the organisation a person is working in

In a view of your own, ask which organisation the signed-in person is working in with
`get_current_organization(request)`. It returns an organisation, or `None` for a visitor who is
not signed in and for a person who belongs to none:

```python
from mvp_accounts.organizations.current import get_current_organization


def dashboard(request):
    organization = get_current_organization(request)
    ...
```

A person works in their first organisation by name until they choose another. The choice lasts
for the browser session, and reading it never changes it. Whenever the chosen organisation is no
longer theirs, or no longer active, they are back in their first remaining one.
`CurrentOrganization` is the class behind the function. Its `get(request)` does the same, and
its `set(request, organization)` chooses one, changing nothing for an organisation the person
does not belong to.

### Who may create organisations

Every signed-in person may create an organisation. To limit it, set
`MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS` to the dotted path of a function that takes the
signed-in person and says whether they may:

```python
# settings.py
MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS = "myproject.access.teachers_only"
```

```python
# myproject/access.py
def teachers_only(user):
    return user.groups.filter(name="teachers").exists()
```

Left unset, or set to `None`, every signed-in person may. A visitor who is not signed in never
may, and your function is not called for one. The same question is asked by
`may_create_organizations(user)` in `mvp_accounts.organizations.access`, which you can call
yourself. Whatever your function returns is read as true or false, and a path that does not
import raises `ImportError`.

### Create an organisation

A person who may create organisations opens the Organisations page and chooses Create.
`CreateOrganizationView`, routed as `account_organization_create`, asks for a name, up to the
length django-organizations allows and with no control or text-direction characters, and makes the person the
owner and an admin. Names need not be unique. A person the setting below refuses gets a 403 on
the page and on the form, and is not shown the button. `OrganizationForm` is the form, and its
`create(user)` does the work.

### Open an organisation

`OrganizationView`, routed as `account_organization`, shows the members, the owner first, then the
admins, then the members, each by name, with the row of the person looking marked. Owners and
admins also see the pending invitations. Only a member can open it. A person who does not belong,
a superuser included, and an organisation that is not active, get a 404, so nothing tells them the
organisation exists. A member who lacks the role a page needs gets a 403.

To build a page of your own on the same rules, subclass `OrganizationMixin` in
`mvp_accounts.organizations.views`. It finds the organisation from `pk` among the person's own,
and `required_role` is `OrganizationMixin.MEMBER`, `ADMIN` or `OWNER`.

### Invite someone

An owner or an admin chooses Invite on the organisation's page. `InviteView`, routed as
`account_organization_invite`, asks for an email address through `InviteForm`. It refuses an address
a member already holds, whether it is their account's or one allauth lists for them and they
have confirmed, in any case, and sends nothing. Inviting an address that already has a pending invitation sends its
email again and keeps the invitation.

`InvitationBackend`, in `mvp_accounts.organizations.backends`, creates the invitation and sends
one email with an HTML part on the site's email layout and a plain text part. Its
`invite(request, organization, address, sender)` does it. The email goes out from
`DEFAULT_FROM_EMAIL` with no reply address, after the write commits, and names the person who
invited by their full name, or their email address when they have no name. Its link goes to the
invitation page, routed as `account_organization_invitation` and answered by `InvitationView`
(see "Join an organisation"). The backend serves no URLs, and no django-organizations setting
names it.

To change the email, write templates at the same paths in your project's template directory:
`mvp_accounts/email/organization_invitation.html` and `mvp_accounts/email/organization_invitation.txt`.
They receive `organization`, `inviter_name` and `url`.

### Remind an invitee

Each pending invitation has a Remind button for owners and admins. `RemindView`, routed as
`account_organization_remind`, takes a POST only and sends the same email again, leaving the
invitation as it was. An invitation that is accepted, or belongs to another organisation, is a 404.
`InvitationBackend.remind(request, invitation)` sends it.

### Join an organisation

The invitation's link opens `InvitationView`, routed as `account_organization_invitation`. The
page is one of six states, each marked on the page with a `data-state` attribute:

- `open`: the person is signed in with an account that holds the invited address, confirmed. The
  page names the organisation and who invited them, and Accept makes them a member with the
  member role and takes them to the organisation's page. "Not now" goes to the Account Center and
  leaves the invitation pending.
- `unconfirmed`: the account lists the address and has not confirmed it. The page offers allauth's
  confirmation email and a link to the email addresses page, and accepting, even by POST, does
  nothing until it is confirmed.
- `other_address`: the account does not hold the address. The page says the invitation was sent
  to another address and nobody joins.
- `member`: the person already belongs. The page says so and the invitation stays pending.
- `unusable`: the invitation was accepted, its organisation is gone or not active, or the link
  names nothing. The answer is a 410, the same for each reason.
- `signed_out`: the visitor is not signed in.

The `signed_out`, `other_address` and `unusable` pages name neither the organisation, nor who
invited, nor the invited address, so a forwarded or stale link tells a stranger nothing. Accepting
is a POST only, and it reads the state again inside a transaction that locks the invitation, so a
second POST, or two at once, make one member.

A visitor who is not signed in is offered Sign up first and Sign in, each a link with `next` set to
the invitation, so they come back to it. With allauth the links go to `account_signup`, left out
when `is_open_for_signup` says sign-up is closed, and `account_login`. Without allauth the one
link goes to your `LOGIN_URL`. A person who signs up from an invitation returns to the page in the
`unconfirmed` state until they follow allauth's confirmation email, then opens the invitation again
and accepts. django-organizations' own registration form is never routed. Do not route its
own invitation or registration URLs beside this package either: they accept the same
invitations, by the same link, with no check of the address.

`InvitationBackend` decides all of this. `get_invitation(guid)` reads the link's invitation,
`get_state(invitation, user)` returns one of `SIGNED_OUT`, `OPEN`, `UNCONFIRMED`, `OTHER_ADDRESS`,
`MEMBER` or `UNUSABLE`, and `accept(guid, user)` returns `JOINED` when the person became a member,
otherwise the state that stopped them. `holds_address(user, address)` is allauth's
`has_verified_email` where allauth is installed, and otherwise compares the address with the
account's own email, in any case. `holds_unconfirmed(user, address)` says whether allauth lists the
address for the person as unconfirmed.

### Leave an organisation

Every member has Leave in the "more" menu beside the organisation's title. `LeaveOrganizationView`,
routed as `account_organization_leave`, asks them to confirm, and confirming removes their
membership and withdrawing the invitations they sent that nobody has accepted, so the organisation
is gone from their list and, if it was the one they were working in,
`get_current_organization` returns their next one. The owner cannot leave: their page says to
hand ownership to another member or delete the organisation first, with a link to each, and a
POST from them changes nothing. Someone who does not belong gets a 404.

### Rename or delete an organisation

An owner or an admin chooses Rename from the "more" menu beside the title. `RenameOrganizationView`,
routed as `account_organization_rename`, asks for the name with the same form as creating, and every
member sees the new one. Only the owner is offered Delete, last in the same menu.
`DeleteOrganizationView`, routed as `account_organization_delete`, asks them to confirm on its own
page, and deleting removes the organisation, its members' membership and its pending invitations. An
admin gets a 403 on both the page and the POST.

Where a person is named on a page or in the email, `get_display_name(user)` in `mvp_accounts.utils`
gives their full name, or their email address when they have none.

### Change a member's role

An owner or an admin sees a menu on each member's row, except the owner's, that offers the opposite
role: Make admin on a member, Make member on an admin. `ChangeMemberRoleView`, routed as
`account_organization_member_role` with the organisation's `pk` and the member's `user_pk`, takes a
POST only, with a `role` of `admin` or `member` that `RoleForm` checks, and applies it at once. Any
other value changes nothing and shows an error message. The member is found among this
organisation's own memberships, so a `user_pk` of a person who belongs only to another organisation
is a 404 and neither organisation changes. The owner's role is never changed: that request is a 403,
and the owner's row has no menu. A plain member gets a 403 and sees no menu. `MemberMixin`, in
`mvp_accounts.organizations.views`, is the base of every page that acts on one member: it guards
the page for an admin, finds the membership in `membership` and refuses the owner.

### Remove a member

An owner or an admin chooses Remove in a member's row menu. `RemoveMemberView`, routed as
`account_organization_member_remove`, asks them to confirm on its own page, which names the member by
their email address, and confirming removes their membership and withdraws the invitations they
sent that nobody has accepted. The owner cannot be removed and
neither can the person themselves, who leaves instead: each is a 403, and neither row offers the
link. A `user_pk` of someone who is not a member of this organisation is a 404. A person who was
removed can be invited again.

### Hand over ownership

The owner chooses Hand over ownership in the "more" menu, between Rename and Leave, or on their own
leave page. `HandoverView`, routed as `account_organization_handover`, shows a searchable select
of the other members, by name, from `HandoverForm`, whose `media` the page renders. Choosing one and
confirming makes that member the owner and an admin, in one transaction, and the former owner stays
on as an admin. A value that is not another member of this organisation is refused on the field and
nothing changes. An organisation with nobody else in it shows the page without the form and offers
deleting. An admin or a member gets a 403 on the page and the POST, and is offered no link to it.

### Switch organisation

A person in more than one organisation chooses the one they work in with `SwitchOrganizationView`,
routed as `account_organization_switch`. It takes a POST with the organisation's primary key as
`organization` and, as `next`, the address to return to. `SwitchForm` validates both fields. The
choice is the one `get_current_organization` returns from then on, on every page, until they choose
again or the session ends. A person who does not belong to the organisation, an organisation that is
not active and a value that is not a primary key change nothing, and leave an error message. `next`
is followed only when it is an address on this site, over https when the request is secure,
otherwise the person is returned to the organisations page. A visitor is sent to sign in and a GET
is a 405.

Two components draw the switcher, and a project places them (see the next section). Each draws
nothing for a visitor, for a person in no organisation and in a project that has not routed the
switch view:

- `mvp_accounts.organizations.switcher` is for the navigation bar. The button is the organisation
  the person works in, and the panel under it is no wider than it needs to be: their organisations,
  a button for each that switches to it, and a link to the organisations page.
- `mvp_accounts.organizations.switcher_rows` is the same list as rows for a menu, such as the
  account menu. Its `form_id` attribute is the id of the form its buttons submit, which each
  placement on one page needs to be its own.

Both read what they draw from the `organization_switcher` tag in the `mvp_accounts_organizations`
library, which a template of your own may use too:

```django
{% load mvp_accounts_organizations %}
{% organization_switcher as switcher %}
{% if switcher.current %}Working in {{ switcher.current.name }}{% endif %}
```

It gives `current`, the organisation the person works in, `organizations`, their active
organisations by name, and `may_create`, whether `MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS` lets
them create one. Without a request, for a visitor, for a person in no organisation and in a
project without django-organizations, `current` is `None`, `organizations` is empty and `may_create`
is `False`. It never writes the session.

### Place the switcher

The package does not draw the switcher for you, because it cannot know your application shell. You
place the two components.

**The navigation bar.** django-mvp draws the Cotton component names listed in
`MVP_CONFIG["layout"]["navbar"]["end"]`, with no attributes:

```python
# settings.py
MVP_CONFIG = {
    "layout": {"navbar": {"end": ["mvp_accounts.organizations.switcher"]}},
}
```

To hide it on a phone, where the account menu below carries the same rows, list a component of your
own that wraps it, such as `templates/cotton/myproject/organization_switcher.html`, and list
`"myproject.organization_switcher"` instead:

```django
{% load mvp_accounts_organizations %}
{% organization_switcher as switcher %}
{% if switcher.current %}
  <div class="hidden sm:block">
    <c-mvp_accounts.organizations.switcher />
  </div>
{% endif %}
```

Testing `switcher.current` keeps the wrapper itself from drawing an empty box for a person in no
organisation.

**The account menu.** `mvp.user.sidebar-menu` takes extra rows in its default slot, and the
sidebar's footer draws it. Override the footer in your project, at
`templates/cotton/app/sidebar/footer.html`, as the package's own footer with the rows in the slot:

```django
<c-vars bg="mvp-sidebar-bg" />
<div class="{{ bg }} mvpl-footer mvp-sidebar-footer w-full border-t border-line p-2">
  <c-mvp.user.sidebar-menu>
    <c-mvp_accounts.organizations.switcher_rows />
  </c-mvp.user.sidebar-menu>
  <c-mvp.actions.login variant="primary" size="md" full />
</div>
```

Both placements are on one page, so the rows take a `form_id` each: the bar's panel gives its own,
and the rows in the account menu use the default. Route `mvp_accounts.organizations.urls` too,
since the components draw nothing while `account_organization_switch` does not resolve.

## Emails

Every email allauth sends has an HTML part drawn on django-mvp's email layout,
so it arrives with the site's logo, name and theme colours, in light and dark
mode. That covers email confirmation, sign-in and password reset codes and
links, the "account already exists" and "unknown account" emails, and the
notifications allauth sends after a change to an account, including the
two-factor and connected-account ones.

The subject and the plain-text part stay allauth's own. The HTML part is a
template at allauth's own name, `<prefix>_message.html`, which allauth sends
alongside its plain text whenever it finds one. Notifications are sent only
when the project turns on `ACCOUNT_EMAIL_NOTIFICATIONS`.

To change one, write a template at the same path in your project's template
directory, such as `templates/account/email/password_reset_key_message.html`.
The notifications all extend `account/email/base_notification.html`, so
replacing that one changes all of them. How the layout picks up the logo and
colours, and how to check an email in a mail catcher, is in
[django-mvp's email guide](https://github.com/django-mvp/django-mvp/blob/main/docs/developer/email.md).

## Quickstart

### Roles, sign-up and what the package leaves to you

- The package sets no django-organizations setting, and needs none. Its pages use their own
  invitation backend, so nothing in your `settings.py` names one.
- A role says who runs an organisation and nothing more. An owner, an admin and a member have
  the same access to everything in your project, and what each may do with your own objects is
  yours to decide.
- With allauth, accepting an invitation needs an address the person has confirmed. A person who
  signs up from an invitation comes back to it, and where your site does not confirm addresses at
  sign-up they confirm the address first and open the link again. Without allauth, the account's
  own email is trusted as it stands, so a project without allauth that turns invitations on
  verifies that field itself.
- The organisation pages read a person's name from `get_full_name()` and their address from the
  user model's email field, so the user model needs both, as Django's `AbstractUser` has.
- An organisation whose owner's account was deleted has no owner. Its pages keep working for the
  members, and only deleting it and handing it over, which are the owner's alone, are
  unavailable. Delete it in the Django admin or your own code. An organisation with no members
  left cannot be joined: its invitations can no longer be used.
- The package does not rate-limit the invite and remind routes. Inviting any address is the
  feature, and a reminder sends the email again. Limit them in your project if they are exposed to
  people you do not trust.
- Paying for an organisation's places is django-mvp-payments'. This package depends on no payment
  provider.

<!--
  The smallest complete example: what goes in the view, what goes in the
  template, and what appears on the page. Real code that runs, not a sketch.
  If the example needs three files, show three files.
-->

## Public surface

<!--
  Everything a host project can touch: components and their attributes,
  settings, template tags, models, views. Being able to list it exhaustively is
  a feature of a package this size, and the list is what makes an addition to
  it a deliberate decision rather than a side effect.
-->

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

It also seeds organisations. Greenfield School belongs to `staff.user@example.com`, with
`super.user@example.com` as an admin, `regular.user@example.com` as a member and two pending
invitations whose links are the same after every run. `regular.user@example.com` owns a second
organisation too, so belongs to two. `social.user@example.com` belongs to none, and so does
`student.user@students.example.com`, whose address the demo's create-access function refuses.
The "Working in" page reports `get_current_organization` for whoever is signed in. The demo places
the switcher both ways: a component of its own, `demo.organization_switcher`, wraps the bar
component and hides it on a phone, and the demo's sidebar footer puts the rows in the account menu.

## Changelog

See [CHANGELOG.md](https://github.com/django-mvp/django-mvp-accounts/blob/main/CHANGELOG.md).

## License

MIT. See [LICENSE](https://github.com/django-mvp/django-mvp-accounts/blob/main/LICENSE).
