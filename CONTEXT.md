# django-mvp-accounts

Domain vocabulary for django-mvp-accounts: sign-up, sign-in, account
management and API access for django-mvp projects, assembled from third-party
packages.

The terms below are the ones to use in issues, commits and tests. Several exist
because allauth, Django and Django REST framework each use the same English
words for different things.

## Core concepts

**Host project**:
The Django project that installs this package. It owns the theme, the base
template, the user model and the URLs. This package renders into it and decides
none of those.
_Avoid_: consumer, client, downstream.

**Account**:
A person's identity on the host project — the user record, the email addresses
attached to it, and the ways they can prove it is theirs. Creating and changing an
account is what the authentication package provides and this package presents.
_Avoid_: profile (the host project's own data about a person, which this
package does not own), user (fine in code, where it means the Django model, but
not as a synonym for the whole account).

**Authentication package**:
The third-party Django package that provides accounts, sign-in and recovery.
This package is not tied to one, but django-allauth is the only one supported
so far. Behaviour specific to it is named as allauth's, never presented as how
accounts work in general.
_Avoid_: backend (Django's authentication backends are a different thing),
provider (allauth's word for a social login service such as GitHub).

**Sign-in**:
Proving who you are to the site in a browser, ending in a session. Covers
password, social and passwordless sign-in, and a second factor where one is set
up.
_Avoid_: login and log in (allauth's URL names use them, the prose here does
not), authentication as a synonym (it also covers API tokens).

**Access**:
Being able to reach your own account, through a browser session or an API
token. The whole package is about access in this sense.
_Avoid_: using it to mean what a signed-in person is allowed to do. That is
authorisation, which this package does not handle (see below).

**API token**:
A secret a person creates for themselves to reach the host project's API
without a browser. They can create several, choose when each expires, see the
first characters of each and the days it was created and expires, and revoke
any of them. There is no last-used time. Exists when the host project has
installed django-rest-knox and routed this package's tokens pages.
_Avoid_: API key (a key usually identifies a program rather than a person),
access token (OAuth's term, for a token issued to a third-party application),
password.

**Account management**:
The pages a signed-in person uses to change their own account: email
addresses, password, second factor, connected social accounts, active
sessions, and API tokens.
_Avoid_: settings (Django settings), dashboard, admin (Django's admin site,
which is for staff managing other people's accounts).

**Second factor**:
A proof of identity asked for in addition to the password, or a step-up before a
sensitive change: an authenticator app code, a recovery code, a security key or a
passkey. The host project decides which of these are on.
_Avoid_: 2FA and MFA in prose (allauth's settings and URLs use them, the
prose here does not), authenticator (allauth's word for one stored second factor).

**Passkey**:
A security key or device credential that can also be used to sign in without a
password. allauth treats it as one kind of authenticator, stored and managed
alongside security keys.
_Avoid_: using it for every security key. A key that only serves as a second factor
is a security key, not a passkey.

**Signed-in session**:
One browser or device where a person is currently signed in to their account.
The sessions page lists them, and can sign out all but the one being used.
_Avoid_: login (allauth's URL names use it, the prose here does not), device
(a browser is what is recorded, and one device can hold several).

**Entrance**:
The pages someone sees before they are signed in: sign-in, sign-up, password
reset and email verification. They render outside the application shell's
navigation, because a person who is not signed in has nowhere to navigate to.
_Avoid_: auth pages, login screens.

**Entrance layout**:
What is drawn around an entrance page: a centred card unless the host project chooses otherwise. The
host project chooses by writing `mvp_accounts/entrance/base.html`, which wraps the page's pieces in
a component.
_Avoid_: theme (the colours, which are django-mvp's), style, skin.

**Piece**:
One part of an entrance page handed to the entrance layout to place: the logo, the heading, the form,
the buttons that skip the form, and the link to the other page.
_Avoid_: section, block (a Django template block is how a page fills a piece, not the piece).

**AI assistant**:
A program a person runs or uses on their own behalf, such as Claude, ChatGPT or a
command-line agent, that acts on the host project's MCP server as that person. Also the
name of the Account Center page where a person sees and disconnects the ones they have
approved.
_Avoid_: bot, agent as a synonym for a person's own AI assistant, app (an assistant
may be a website, a desktop program or a terminal tool).

**Connection**:
One AI assistant a person has approved on the consent page and not disconnected. There is
one per assistant, however many times it was approved, and it is read from
django-mcpz's own records, never stored by this package. Disconnecting it revokes that
person's tokens for the assistant.
_Avoid_: link, integration, authorisation (django-mcpz's word for the approval itself).

**Consent page**:
The page django-mcpz sends a person to when an AI assistant asks to connect, where they
approve or refuse. django-mcpz decides what it does. This package draws it on the entrance
layout.
_Avoid_: authorize page, login page.

**Organisation**:
A group of accounts with a name, kept by django-organizations. It has one owner and any number
of other members, and a person may belong to several. The package draws the pages for a
person's organisations in the Account Center and stores nothing about them itself.
_Avoid_: team, group (Django's `Group` is authorisation and out of scope), account (a person's
identity, never a group of them), tenant.

**Member**:
A person who belongs to an organisation, with the role owner, admin or member. An owner is
also an admin. A role says who runs the organisation and grants nothing in the host project.
_Avoid_: user (fine in code), participant, role as a synonym for the person.

**Owner**:
The one member who has the last word on an organisation: only they may delete it or hand it
over. They cannot leave until they have handed it over. An organisation whose owner's account
was deleted has no owner until it is deleted.
_Avoid_: creator (the first owner is the creator, a later one is not), admin (an owner is an
admin, and an admin is not an owner).

**Admin**:
A member who runs the organisation day to day: renaming it, inviting people, reminding
invitees, changing a member's role and removing members. The owner is also an admin.
_Avoid_: manager, moderator, staff (a Django account flag that means something else).

**Invitation**:
An organisation's offer of membership to an email address, sent by an admin and pending until
the person holding that address, signed in with it confirmed, accepts. It is a link with its
own page, whether or not the invited person has an account yet.
_Avoid_: invite as a noun, request (a person asking to join, which does not exist here).

**Current organisation**:
The organisation a signed-in person is working in. It lasts for the browser session, begins as
their first organisation by name, and a view of the host project reads it. It is not saved to
the account.
_Avoid_: active organisation (django-organizations' word for one that is not switched off),
selected, default.

## Terms deliberately not used

**Access control, permissions, groups**: authorisation, meaning who may do
what. Out of scope. They belong to the host project. "Role" is used only for a
member's place in an organisation (owner, admin or member), which says who runs
the organisation and grants nothing in the host project.

**Integration**, for a supported third-party package: it was the name of
django-accounts-center's plugin system, which this package does not carry
forward. Name the package instead: "the allauth pages", "API tokens". The word still
appears in two places that are django-mvp's and this package's own names rather than
prose: the `integrations` path of the `mvp_accounts.integrations.mcp` app, and the
"Integrations" section of django-mvp's Account Center where the AI assistant entry is
listed.
