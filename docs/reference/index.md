# Reference

Everything a project can set, load, call or override. Feature descriptions are in the
[guides](../index.md#guides); [Getting started](../tutorial/getting-started.md) covers installation.

## Settings

The package has two settings of its own. Both are optional and read when used, so a change needs no
restart beyond Django's own settings reload.

| Setting | Default | Read by | What it does |
| --- | --- | --- | --- |
| `MVP_ACCOUNTS_API_TOKEN_ACCESS` | `None` | `mvp_accounts.tokens.access.may_use_tokens` | Dotted path of a function that takes the signed-in user and says whether they may hold API tokens. Unset or `None` lets every signed-in person. A path that does not import raises `ImportError` when a page, the menu entry or the card first asks. |
| `MVP_ACCOUNTS_MCP_ENDPOINT` | `"mcp"` | `ConfiguredServer.endpoint_name()` | URL name the project's MCP server is routed under. Used by the AI assistant pages and their system check. |

The package reads other projects' settings without setting them: allauth's `ACCOUNT_*`, `MFA_*`
and `USERSESSIONS_*` settings decide which account pages exist, knox's `REST_KNOX` sets the token
limit and header prefix, and `EASY_ICONS` maps the icon names listed [below](#icon-names).

## System checks

Registered only when `mvp_accounts.integrations.mcp` is in `INSTALLED_APPS`, under Django's `urls`
tag.

| ID | Raised when |
| --- | --- |
| `mvp_accounts_mcp.W001` | No URL has the name in `MVP_ACCOUNTS_MCP_ENDPOINT`. |
| `mvp_accounts_mcp.W002` | The URL that name points to is not an MCP server. |
| `mvp_accounts_mcp.W003` | `django_mcpz.oauth` comes before `mvp_accounts.integrations.mcp` in `INSTALLED_APPS`, so django-mcpz's unstyled consent page wins. |

## Apps

| Dotted path | Label | Purpose |
| --- | --- | --- |
| `mvp_accounts` | `mvp_accounts` | The package: templates, menu entries, template tags and the tokens pages' code. Has no models or migrations. |
| `mvp_accounts.integrations.mcp` | `mvp_accounts_mcp` | The AI assistant pages and the consent page. Needs the `mcp` extra. |

## URLs

Neither include is added for you.

| Include | Route | URL name | View |
| --- | --- | --- | --- |
| `mvp_accounts.tokens.urls` | `""` | `account_api_tokens` | `TokensView` |
| | `create/` | `account_api_token_create` | `CreateTokenView` |
| | `<path:token_key>/revoke/` | `account_api_token_revoke` | `RevokeTokenView` |
| `mvp_accounts.integrations.mcp.urls` | `""` | `account_assistant` | `AssistantView` |
| | `<int:pk>/disconnect/` | `account_assistant_disconnect` | `DisconnectView` |

## Template tags

### `{% load mvp_accounts %}`

| Tag | Returns |
| --- | --- |
| `{% may_use_api_tokens %}` | `True` when the request's user may hold API tokens under `MVP_ACCOUNTS_API_TOKEN_ACCESS`, `False` for anyone else and when the context has no `request`. |
| `{% sign_up_is_open %}` | What the account adapter's `is_open_for_signup` answers for the request. Uses allauth's current request when the context has none, and is `True` when there is no request at all. |

Both take the template context and are used with `as`: `{% sign_up_is_open as sign_up_open %}`.

### `{% load mvp_accounts_assistant %}`

Needs the `mcp` extra.

| Name | Kind | Returns |
| --- | --- | --- |
| `assistant_tools` | tag | The tools a connected assistant can use for the signed-in person, as dicts with `title`, `description` and `changes`. Takes an optional `resource`, the server address as the consent page carries it; empty means the project's own server. Needs the `request` context processor. |
| `client_kind` | filter | `{{ client|client_kind:redirect_hosts }}` gives the `ClientKind` of a client approved with one host or a list of hosts. |
| `publisher` | filter | `{{ client|publisher }}` gives the host a published client's ID is served from, or `""`. |

## Components

Cotton components, used as `<c-mvp_accounts.…>`. Each one documents its properties in annotations at
the top of its template.

| Component | Properties and slots |
| --- | --- |
| `<c-mvp_accounts.entrance.card>` | Slots `logo`, `title`, `providers`, `footer` and the default slot. The default entrance layout: one centred card. |
| `<c-mvp_accounts.token.created>` | `value` (the complete token), `header_prefix` (default `Token`), `done_url`. A token shown for the only time, with a copy button. |
| `<c-mvp_accounts.assistant.connection>` | `connection` (required, a `Connection`), `plain`. Slots `badges`, `details`, `actions` and the default slot. One connected assistant as a list row. |
| `<c-mvp_accounts.assistant.kind>` | `kind` (required, a `ClientKind`), `host`, `label`. The badge saying where an assistant's name comes from. |
| `<c-mvp_accounts.assistant.tools>` | `tools` (required), the list `assistant_tools` returns. One row per tool. |

`token.created` belongs to the tokens pages. The three `assistant` components come with the
`mvp_accounts.integrations.mcp` app.

## Classes

### Menu entries: `mvp_accounts.menus`

| Name | Purpose |
| --- | --- |
| `AccountEntry(*args, pages=(), **kwargs)` | A django-mvp menu item that is current on its own page and on each view name in `pages`. Append it to `mvp.menus.AccountCenterMenu`. |
| `AccountGroup(*args, pages=(), **kwargs)` | A menu group that is also current on the view names in `pages`. |
| `signed_in_view_name(request)` | The view name a signed-in request resolved to, or `None` for a visitor or an unresolved request. |

### API tokens

| Name | Module | Purpose |
| --- | --- | --- |
| `may_use_tokens(user)` | `mvp_accounts.tokens.access` | The one place `MVP_ACCOUNTS_API_TOKEN_ACCESS` is read. `False` for a visitor without calling the project's function. |
| `TokenPageMixin` | `mvp_accounts.tokens.views` | Lets in whoever `may_use_tokens` allows, sends a visitor to sign in and answers 403 to anyone else. Offers `get_working_tokens()` and `is_at_limit()`. |
| `TokensView`, `CreateTokenView`, `RevokeTokenView` | `mvp_accounts.tokens.views` | The three pages. Include `mvp_accounts.tokens.urls` rather than the views. |
| `CreateTokenForm` | `mvp_accounts.tokens.forms` | A `lifetime` choice: `7d`, `30d` (initial), `90d`, `1y` or `never`. `get_expiry()` returns a `timedelta`, or `None` for `never`. |

The tokens module imports django-rest-knox, so import it only in a project that installs it.

### AI assistant: `mvp_accounts.integrations.mcp`

| Name | Module | Purpose |
| --- | --- | --- |
| `AssistantView`, `DisconnectView` | `views` | The assistant page and its disconnect confirmation. |
| `Connection` | `connections` | One connected assistant: `client`, `user`, `connected_at`, `last_active_at`, `redirect_hosts`, and the properties `pk`, `name`, `kind`, `is_local`, `publisher`. `Connection.for_user(user)` lists a person's, newest first; `Connection.get(user, pk)` returns one or `None`; `disconnect()` revokes its tokens. |
| `ClientKind` | `clients` | `PUBLISHED`, `LOCAL` or `SELF_REGISTERED`. `ClientKind.of(client, redirect_hosts)` decides; `ClientKind.publisher(client)` names the host; the properties `source`, `colour` and `icon` are what templates draw. |
| `ConfiguredServer` | `servers` | The server `MVP_ACCOUNTS_MCP_ENDPOINT` names. `endpoint_name()`, `details(request)` (`server_url` and `server_title`, or `{}`) and `tools(request, resource="")`. |

## Menu entries

All are appended to `mvp.menus.AccountCenterMenu`. An entry whose page is not routed is dropped.

| Section | Entry name | Label | View name | Shown when |
| --- | --- | --- | --- | --- |
| Account | `email` | Email | `account_email` | allauth is installed |
| Account | `password` | Password | `account_change_password` | allauth is installed |
| Account | `phone` | Phone number | `account_change_phone` | `"phone"` is in `ACCOUNT_SIGNUP_FIELDS` |
| Account | `connections` | Connected accounts | `socialaccount_connections` | `allauth.socialaccount` is installed |
| Account | `two_factor` | Two-factor authentication | `mfa_index` | `allauth.mfa` is installed |
| Account | `sessions` | Sessions | `usersessions_list` | `allauth.usersessions` is installed |
| Account | `api_tokens` | API tokens | `account_api_tokens` | The tokens routes are included and `may_use_tokens` says yes |
| Integrations | `assistant_connections` | AI assistant | `account_assistant` | The assistant routes are included |

The landing page has a card for each entry except the AI assistant.

## Templates

### Template blocks a project can fill

| Template | Block | Holds |
| --- | --- | --- |
| `mvp_accounts/entrance/base.html` | `layout` | The entrance layout. The package's version wraps `{{ block.super }}` in `<c-mvp_accounts.entrance.card>`; a project's own file of this name wraps it in another component. |
| `mvp_accounts/entrance/layout.html` | `logo`, `heading`, `providers`, `content`, `footer` | The pieces the layout hands the component, each as a slot. |
| `mvp/account/overview.html` | `account.cards` | Cards on the Account Center landing page. |
| `mvp_accounts/assistant/connection.html` | `connection.badges`, `connection.details`, `connection.actions`, `connection.extra` | Additions to every connection row. |
| `mvp_accounts/assistant/index.html` | `assistant.extra` | Extra content at the foot of the AI assistant page. |
| `django_mcpz/oauth/authorize.html` | `consent.access` | A choice posted with Allow and Don't allow. |

### What the package replaces

Django uses the first installed app's version of a template, so these replace allauth's and
django-mvp's. To change one, put a template at the same path in your own project.

- `account/` pages: `login.html`, `logout.html`, `signup.html`, `signup_closed.html`,
  `verified_email_required.html`, `base_entrance.html`, and `snippets/warn_no_email.html`.
- `allauth/layouts/`: `base.html`, `entrance.html`, `manage.html`.
- `allauth/elements/`: the element templates allauth draws every form, button, table and panel
  with. They keep the ids and data attributes allauth's scripts look for.
- `socialaccount/`: `connections.html` and `login_redirect.html`.
- Emails, as `<prefix>_message.html` parts under `account/email/`, `mfa/email/` and
  `socialaccount/email/`. The notifications extend `account/email/base_notification.html`.
- `mvp/account/overview.html`: the Account Center landing page's cards.
- `mvp_accounts/tokens/`: `list.html`, `create.html`, `revoke.html`.

## Icon names

The package's templates draw these names through django-easy-icons. Map each in `EASY_ICONS`.

| Name | Drawn for |
| --- | --- |
| `email`, `password`, `phone`, `link`, `lock`, `login`, `key` | The Account Center entries and cards. |
| `assistant`, `plug`, `tools`, `local-agent`, `disconnect` | The AI assistant pages. |
| `add`, `info`, `warning`, `copy` | The tokens and assistant pages, for names django-mvp already documents. |
| The allauth provider id (`github`, `google`) and `openid` | The social sign-in buttons. The package ships none. |
