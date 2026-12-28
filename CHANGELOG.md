# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

<!--
  Everything not yet released goes under [Unreleased], grouped by change type:
  Added, Changed, Deprecated, Removed, Fixed, Security. Prepare Release promotes
  that section to a version heading and dates it.

  Do NOT write a version heading by hand. Tag Release fires on any push to main
  that touches pyproject.toml, and the only thing stopping it cutting a release
  from that push is the absence of a `## [X.Y.Z]` section matching the version
  in pyproject.toml. Writing one here defeats that guard, and the repository
  ends up with a tag and a GitHub Release for a version nobody prepared.

  Write for someone deciding whether to upgrade. Say what changed for them and
  what they have to do about it, not which files moved.
-->

## [Unreleased]

<!-- scriv-insert-here -->

## [v0.6.5] - 2026-12-28

### Changed

- A draft pull request, and one that changes only documentation or a release, no longer runs the test suite. A change to the code or its configuration still does. A failure of the tests on `main` opens an issue, and a lock file conflict between `main` and an open pull request is resolved automatically.

- The system check for `MVP_ACCOUNTS_MCP_ENDPOINT` is registered under Django's `urls` tag, so `python manage.py check --tag urls` now includes it. It still runs in a plain `python manage.py check`.

## [v0.6.4] - 2026-12-21

### Changed

- The lock file, used for development and CI, moves to django-mvp 0.52.1 and django-cotton 2.10.0

## [v0.6.3] - 2026-12-14

### Changed

- django-mvp 0.52 is allowed.

## [v0.6.2] - 2026-12-13

## [v0.6.1] - 2026-12-11

### Changed

- Requires django-mvp 0.50 (`>=0.50.0,<0.51`).

## [v0.6.0] - 2026-12-10

### Added

- An optional AI assistant page for a project that serves an MCP server with django-mcpz. Install the `mcp` extra, add `mvp_accounts.integrations.mcp` to `INSTALLED_APPS` ahead of `django_mcpz.oauth` and include its URLs: the Account Center gets an "AI assistant" entry under "Integrations". `MVP_ACCOUNTS_MCP_ENDPOINT` names the URL your MCP endpoint is routed under (default `mcp`), and `manage.py check` warns when it does not exist. Projects that do not add the app are unchanged.
- The AI assistant page draws six icon names to map in your `EASY_ICONS`: `assistant`, `plug`, `tools`, `published`, `local-agent` and `disconnect`. The demo project maps them and has a `seed_assistant_connections` command that creates sample connections.

- The consent and error pages of django-mcpz are drawn on the project's entrance layout. The consent page says where the assistant's name comes from and warns about a name the assistant gave itself. A project fills the `consent.access` block, which is inside the form, to offer a choice of access. The error page links to the AI assistant page.
- A person can disconnect an assistant from the AI assistant page. Disconnect opens a confirmation, and confirming revokes every access and refresh token the assistant holds for that person at once: its next request is refused and it cannot refresh. `Connection.disconnect()` does the same from code, and the new `account_assistant_disconnect` route is served by `DisconnectView`.

- The AI assistant page lists the assistants a person has connected, newest first, with the host each returns to, the date and time it was connected, how long ago it was last active, and an explanation behind each badge. A screen reader announces each badge button as "About <name>'s connection". Each row is the `<c-mvp_accounts.assistant.connection>` component, with slots `badges`, `details` and `actions`, a default slot under the row's facts and a `plain` option that leaves out the actions. A project adds to every row by extending `mvp_accounts/assistant/connection.html` and filling its `connection.badges`, `connection.details`, `connection.actions` and `connection.extra` blocks.

- The AI assistant page has a "Connect an assistant" card with the server's address, a copy button and instructions for Claude, ChatGPT and command-line tools. It names the server by its title, or its name when it has none, and is left out when `MVP_ACCOUNTS_MCP_ENDPOINT` names no URL.

- The AI assistant page and the consent page list the tools an assistant can use, each marked "Reads only" or "Makes changes". The list is the server's own tool list for the signed-in person, so a tool whose permission refuses them is left out. The tools are drawn by the `<c-mvp_accounts.assistant.tools>` component, and `ConfiguredServer.tools(request)` returns them from code. Write each tool's title and description for the people who read them.

- The README has four worked examples for extending the AI assistant pages: adding to every connection row, using the row component on your own page, adding a choice to the consent page, and adding a page to the Integrations section. The package's tests run each example, and a test checks that every block, component and menu section an example names exists.

### Changed

- Requires django-mvp 0.48 (`>=0.48.0,<0.49`).

## [v0.5.6] - 2026-12-09

### Changed

- Requires django-mvp 0.47 (`>=0.47.0,<0.48`).

### Fixed

- The Account Center cards (email, password, phone number, connected accounts, two-factor authentication, sessions and API tokens) are links again, and a click anywhere on a card opens its page. Since django-mvp 0.41 a card's header no longer takes a link, so the cards drew their titles and descriptions with no link at all.

## [v0.5.5] - 2026-12-06

### Changed

- Requires django-mvp 0.46 (`>=0.46.0,<0.47`).

## [v0.5.4] - 2026-12-02

### Changed

- Requires django-mvp 0.45 (`>=0.45.0,<0.46`), which brings django-mvp-layout 0.4.

## [v0.5.3] - 2026-12-02

### Changed

- Requires django-mvp 0.42.
- Each card on the Account Center landing page is a link as a whole: an icon, a title and a short description, with no button. The cards for Email, Password, Phone number, Connected accounts, Two-factor authentication, Sessions and API tokens no longer carry a "Manage …" or "Change …" button, and their descriptions are shortened to one line.

## [v0.5.2] - 2026-11-29

### Changed

- Requires django-mvp 0.41, which builds a card from header, body and footer parts. The
  Account Center cards, the API token pages and every allauth panel this package draws use
  `<c-card>` and its parts in place of `<c-mvp.card>`. django-mvp 0.41 also needs
  `"mvp_layout"` in `INSTALLED_APPS`, below `"daisy_cotton"`. A project that overrides one
  of this package's card templates must move it to the new parts as well.

## [v0.5.1] - 2026-11-28

## [v0.5.0] - 2026-11-06

### Added

- Every email allauth sends now has an HTML part on django-mvp's branded email
  layout, with the site's logo, name and theme colours. The subject and the
  plain text stay allauth's. A project overrides one by writing a template at
  the same path.

### Changed

- Requires django-mvp 0.34.0 or later.

### Security

- Creating an API token now asks a person who has not signed in recently to confirm who they are
  first, through allauth's re-authentication step, so a signed-in session left open is no longer
  enough to create a token that lasts. Projects without allauth are unchanged.

## [v0.4.1] - 2026-10-28

### Changed

- Requires django-mvp 0.32.0 or later.

### Fixed

- The API tokens page draws its lead, the line under the title, again. On django-mvp 0.32 it
  had disappeared, because django-mvp renamed `page_subtitle` to `page_lead`.

## [v0.4.0] - 2026-10-21

### Changed

- **Breaking:** Requires django-mvp 0.30.0 or later. A project that upgrades django-mvp from a
  version before 0.29 has to add `"django_filters"` to `INSTALLED_APPS` and move any list view of
  its own to a filterset. django-mvp's
  [changelog](https://github.com/django-mvp/django-mvp/blob/main/CHANGELOG.md) lists what else
  changed in those releases.

### Fixed

- The alerts on the API tokens pages and allauth's messages show their icon again. daisy-cotton
  0.2 stopped choosing one from the colour, so this package now names it.

## [v0.3.0] - 2026-10-13

### Added

- A project can choose how the pages seen before signing in are laid out. Add
  `mvp_accounts/entrance/base.html` to your templates, extend `mvp_accounts/entrance/layout.html`,
  and wrap `{{ block.super }}` in a Cotton component inside `{% block layout %}`. The sign-in and
  sign-up page blocks in [daisy-cotton-ext](https://github.com/django-mvp/daisy-cotton-ext) fit as
  they are. A project that adds no template keeps the centred card. The README's "Choosing the
  entrance layout" section has the details.
- Entrance pages show the project's brand logo, from django-mvp's `<c-mvp.brand.logo>`, linking
  home. Fill `{% block logo %}` in `mvp_accounts/entrance/base.html` to draw something else, or
  leave the block empty to draw nothing.

### Changed

- The sign-in and sign-up pages are arranged differently. The passkey, emailed-code and social
  provider buttons now sit together, separated from the form by "or", and the link to the other
  page is at the foot of the card in place of the sentence under the heading. The sign-up heading
  reads "Create your account". A project that overrides `account/login.html` or
  `account/signup.html` keeps its own page.
- `allauth/layouts/entrance.html` now extends `mvp_accounts/entrance/base.html`. A project that
  replaced `allauth/layouts/entrance.html` to change the frame around these pages should move that
  to `mvp_accounts/entrance/base.html`.
- Form fields sit closer together on every account page.

## [v0.2.0] - 2026-10-08

### Added

- API tokens pages for projects that use [django-rest-knox](https://github.com/jazzband/django-rest-knox):
  a list of a person's tokens, a page to create one and a page to revoke one, drawn in the
  Account Center, with an "API tokens" entry in its menu and a card on its landing page. They
  appear only when the project installs the new `api` extra, adds `knox` to `INSTALLED_APPS` and
  includes `mvp_accounts.tokens.urls`; a project without django-rest-knox or Django REST
  framework gets nothing and is otherwise unchanged. A person creates a token by choosing how
  long it lasts (7 days, 30 days, 90 days, 1 year or never) and sees its complete value once,
  on the tokens page; the package stores nothing but what knox keeps. Revoking a token asks
  first and takes effect at once; changing a password does not revoke tokens. The pages honour knox's
  `TOKEN_LIMIT_PER_USER`, which knox leaves unset, so a project should set one. Every
  signed-in person may use the pages, unless the project sets `MVP_ACCOUNTS_API_TOKEN_ACCESS` to
  a function that says who may: a person it turns away gets a 403 from the pages and sees no
  entry or card, though tokens they already hold keep working. See "API tokens" in the README.
- The "Account" heading is now drawn in a project without django-allauth too, when the API tokens
  pages are routed.

### Changed

- **Breaking: django-mvp 0.27.0 is now the minimum.** That release draws forms with
  django-mvp-forms in place of crispy-tailwind and takes its basic components from
  daisy-cotton, so a project upgrading this package follows django-mvp's own upgrade notes
  for [0.26.0](https://github.com/django-mvp/django-mvp/releases/tag/v0.26.0) and
  [0.27.0](https://github.com/django-mvp/django-mvp/releases/tag/v0.27.0): add
  `"daisy_cotton"` directly below `"mvp"` in `INSTALLED_APPS`, replace `"crispy_tailwind"`
  with `"mvp_forms"`, and set `CRISPY_TEMPLATE_PACK` and `CRISPY_ALLOWED_TEMPLATE_PACKS` to
  `daisyui`. Nothing else is needed for this package's pages.
- A field drawn on its own, such as the new address on the email page or the phone number
  on the phone page, is a `<fieldset id="<id>-field">` holding a `<label>` and the control.
  A radio or checkbox sits inside its label.

### Fixed

- A field drawn on its own now points at its help text and its errors through
  `aria-describedby`, so a screen reader announces them with the field. The help text has
  the id `<id>-field-description` and the errors `<id>-field-errors`.

## [v0.1.0] - 2026-09-29

### Added

- The package, generated and not yet doing anything.
- Django 6.1 is supported, and tested on every change alongside 5.2 and 6.0.
- django-allauth's sign-in, sign-up, sign-out, sign-in-by-code and account-inactive pages, and its
  "sign-up closed" page, now render as django-mvp entrance pages: no sidebar, one centred card, with
  messages shown above it. allauth's forms, buttons, alerts and headings are drawn from django-mvp's
  components. To use them, list `mvp_accounts` in `INSTALLED_APPS` ahead of `allauth` and `mvp`, and
  include `allauth.urls` and `mvp.urls`. django-allauth 65.19.4 up to, but not including, 66 is
  supported. A template of your own with the same name as one of allauth's still takes precedence.
- allauth's password reset pages (by link and by code) and its email verification pages (by link and
  by code, including "verified email required") render as entrance pages too.
- With allauth installed, django-mvp's Account Center gains Email, Password and Phone number menu
  entries and a card for each page on its landing page. Phone number appears only when phone
  numbers are on. Without allauth the package adds nothing. An English translation catalogue is
  included.
- allauth's account management pages (email, change email, password change and set, phone change
  and phone verification, re-authentication) render in django-mvp's Account Center, inside the
  shell with its sidebar and messages. Pages allauth builds on its entrance base render as
  management pages for a signed-in person, so phone verification after a change is one, and the
  same page during sign-up stays an entrance page. Until django-mvp#358 ships, these pages do not
  get the Account Center's container padding.
- allauth's social sign-in pages (confirm, extra sign-up step, cancelled, failed, and the same-site
  redirect page) render as django-mvp entrance pages. The sign-in and sign-up pages show one button
  for each provider allauth lists, drawn from django-mvp's button with the provider's name. Each
  button's icon is named after allauth's provider id, so your django-easy-icons setup needs an icon
  under each id of a provider you configure. With `DEBUG` off a missing icon raises, as
  `EASY_ICONS_FAIL_SILENTLY` defaults to `DEBUG`. The package ships no provider icons. The demo
  installs allauth's test provider.
- With allauth's social account app installed, django-mvp's Account Center gains a Connected
  accounts menu entry, in the "Account" group after Phone number, and a card on its landing page.
  The connections page renders in the Account Center, and shows allauth's errors above its
  markup, including its refusal to disconnect the only way a person can sign in. Without the
  social account app the entry and card do not appear. The demo seeds an account with a connected
  test provider account and one with no password.
- With allauth's multi-factor app (`allauth.mfa`, from `django-allauth[mfa]`) installed,
  django-mvp's Account Center gains a Two-factor authentication menu entry, after Connected accounts
  in the "Account" group, and a card on its landing page. The two-factor overview, activating and deactivating the
  authenticator app, and the recovery codes pages (view, download, generate) render in the
  Account Center. The overview draws each factor as a card with all of its actions. The QR code is
  always dark on white, in every theme, and the recovery codes are shown in a read-only text
  area. Which factors are enabled stays your choice through allauth's `MFA_*` settings. Without
  the multi-factor app the entry and card do not appear. The demo installs it with the
  authenticator app, recovery codes, security keys, passkey sign-in and trusted browsers turned
  on, and accepts a fixed code (`123456`) for the authenticator app while `DEBUG` is on.
- The second-factor step of signing in, the "trust this browser" prompt and re-authentication with a
  code render as django-mvp pages: the first two as entrance pages, the last in the Account Center.
  The form element keeps the `id` allauth gives it, which the security-key button on the sign-in
  step needs to find its form. The demo seeds `mfa.user@example.com`, with the password `password`,
  an authenticator app and recovery codes; the demo's fixed code passes its second-factor step.
- With `"webauthn"` in `MFA_SUPPORTED_TYPES`, allauth's security-key pages render as django-mvp
  pages: the list, adding, renaming and removing a key, and re-authenticating with one in the
  Account Center. With `MFA_PASSKEY_LOGIN_ENABLED` the sign-in page offers "Sign in with a
  passkey", and with `MFA_PASSKEY_SIGNUP_ENABLED` the two passkey sign-up pages are entrance
  pages. allauth's tables are drawn with django-mvp's table class. Every page keeps the ids and
  data attributes allauth's JavaScript looks for. The security-key list needs
  `django.contrib.humanize` in `INSTALLED_APPS`. Browsers only allow security keys and passkeys
  over HTTPS or on `localhost`. The demo leaves passkey sign-up off, because allauth requires
  mandatory email verification by code for it, among other settings.
- With allauth's user sessions app installed, django-mvp's Account Center gains a Sessions menu
  entry, in the "Account" group after Two-factor authentication, and a card on its landing page. allauth's
  sessions page renders in the Account Center and lists each browser a person is signed in from,
  with its address, browser and the "Current" marker, and a "Last seen at" column when
  `USERSESSIONS_TRACK_ACTIVITY` is on. The page's button signs out every other session without
  asking first, and the confirmation appears in the shell. With one session the button is "Sign
  Out" and uses the site's own sign-out. The table scrolls sideways inside its own area on a narrow
  screen. To use it, install `allauth.usersessions`, its middleware and `django.contrib.humanize`.
  Without the app the entry and card do not appear. The demo signs `regular.user@example.com` in
  from two more browsers.

### Changed

- The minimum django-mvp version is 0.25.0.
- The package is built with hatchling instead of poetry-core, and developed with uv instead of
  Poetry.
