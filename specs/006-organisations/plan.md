# Implementation Plan: Organisations

**Branch**: `006-organisations` · **Spec**: [spec.md](spec.md) · **Research**: [research.md](research.md) · **Tasks**: [tasks.md](tasks.md)

## Summary

A subpackage, `mvp_accounts/organizations/`, for a project that has installed django-organizations
through a new `organizations` extra and included the package's organisation URLs. It draws the
pages for a person's organisations, their members and invitations in the Account Center, gives a
view the organisation the person is working in, and provides a switcher as components the project
places. It adds no model and no migration.

The screens the maintainer approved in a sketch are rebuilt from the rulings he gave on it (*The
look*) with the package's existing components. Everything behind them is built test-first.

## Technical Context

- Python 3.12 or later, Django 5.2 to 6.1, django-mvp 0.54, django-cotton, daisy-cotton,
  django-mvp-forms 0.12 (Tom Select), django-organizations 2.7.
- New optional dependency: `django-organizations>=2.7,<3` as the `organizations` extra and in the
  dev group (done in the branch's first commit after the spec).
- Tests: pytest and pytest-django, `tests/test_organizations/` for this feature
  (a package inside `tests/`, so the library's name is not hidden), factories in
  `tests/factories.py`. Standards: `docs/contributing/standards/testing.md`, `django.md`.
- No stylesheet and no script of its own: the classes the packaged stylesheet emits, and Tom Select
  through its widget's media.

## Constitution Check

| Article | Holds because |
|---|---|
| I Testing | Every task is red, green, refactor. No test asserts wording, a class, an icon or a layout. Rows are found by `data-` attributes, forms by field name, messages by level, links by `href`. |
| II Simplicity | One new optional dependency, no model, no app of its own. |
| III Anti-abstraction | Views over django-organizations' own methods, no wrapper over it. One helper for the invitation's state because the page and the accept step both read it. |
| XII Upstream does the work | Roles, membership, invitations and ownership come from django-organizations. The four parts it lacks are recorded in an ADR with the result of searching its tracker, as amended by FR-022. |
| X Cohesion | The current organisation and the invitation's state sit on classes, with one documented function as the wrapper FR-015 names. |
| XIII Optional capabilities | Nothing imports `organizations` at module level outside `mvp_accounts/organizations/views.py`, `forms.py`, `backends.py` and the code that runs only when it is installed. T005 tests a project without it. |
| XIV Scope | A role grants nothing in the host project. No payment provider. Amended by FR-022. |

## The look

The rulings from the sketch, which every screen keeps. Where a screen is not named, it follows the
API tokens pages: a title row with the action beside the title, a card, a confirmation page with its
buttons in the card footer.

- **One organisation page** shows the members and, for owners and admins, the pending invitations.
  **Invite** is the primary action in the title row. Every other action on the organisation (rename,
  hand over ownership, leave, delete) is in a "more" dropdown beside it, delete last.
- **Lists are daisyUI list rows**, not tables and not badges. A member's role is muted text under the
  name. The list card has no title of its own that repeats the page's, and the rows take no padding
  of their own inside the card's padding, so an email address has room on a phone. Long addresses
  break at word boundaries.
- **A role change applies at once** from the row's menu. Removing a member, leaving, handing over and
  deleting confirm first on their own page.
- **Handing over ownership** is a searchable select of the other members (Tom Select), never radio
  buttons. An organisation with no other member is offered deleting instead.
- **The owner's Leave** leads to a page that says to hand ownership over or delete first, in plain
  text, with no alert inside the card.
- **The invitation's card** on the organisation page is left out when nothing is pending.
- **The invitation page** has a title of its own per state. Signed in with the invited address: the
  organisation, who invited, and Accept, with "Not now". Signed in with another address: plain text
  saying it was meant for that address, no Accept. Already a member, or no longer usable: plain text.
  Signed out: on the entrance layout, with **Sign up** first and **Sign in** after, each returning to
  the invitation.
- **The remove-member page** shows the person's email once, even when they have no name.
- **Buttons.** Footer buttons wrap on a phone. The title row's create button reads "Create" so the
  title is not clipped at 390 wide.
- **The switcher** is two components a project places. One for the navigation bar: the current
  organisation's name as the button, the person's organisations in a panel no wider than it needs to
  be, and a link to the organisations page. One set of rows for the account menu. Neither draws
  anything for a person in no organisation. The demo hides the bar component on a phone and puts the
  rows in the account menu.
- **No link ends with punctuation** in any message or email.

## Design

### Package layout

`mvp_accounts/organizations/` with `__init__.py`, `access.py`, `current.py`, `backends.py`,
`forms.py`, `urls.py`, `views.py`. No name starts with an underscore.
Templates under `mvp_accounts/templates/mvp_accounts/organizations/` and
`mvp_accounts/templates/cotton/mvp_accounts/organizations/`. Email templates under
`mvp_accounts/templates/mvp_accounts/email/`. The template tags are a library,
`mvp_accounts/templatetags/mvp_accounts_organizations.py`, whose imports of django-organizations sit
inside `current.py` methods that run only when it is installed. Tests mirror the source: `tests/
test_organizations/` with one module per source module (`test_access`, `test_current`,
`test_backends`, `test_forms`, `test_urls`, and `test_views` with one class per page), the switcher
in `tests/test_templatetags/`, the menu in `tests/test_menus.py`.

### Who may do what (FR-006, D16)

`views.py` has a base view that requires sign-in, looks the organisation up among the signed-in
person's own active organisations (404 otherwise) and exposes two guards that call
`is_admin` and `is_owner` (403 otherwise). The lookup is `Organization.active.get_for_user(user)`.
A member named in a URL (`user_pk`) is looked up in that organisation's own memberships, and is a 404
when it is not there. The owner predicate reads a missing owner record as nobody being the owner (D22). Rename, invite, remind, change a role and remove a member
require admin. Delete and hand over require owner. Viewing the organisation and leaving require
membership. Each page and each POST goes through the guard, and a POST never trusts a hidden field.

### Creating and the setting (FR-007, FR-008, D17)

`access.may_create_organizations(user)` reads `MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS`, as
`tokens/access.py` reads its setting, and never imports django-organizations. The create view calls it
on GET and POST and refuses with 403. The title row and the Account Center offer Create only when it
holds. The form holds one field, the name, and `create_organization(user, name)` does the rest.

### The current organisation (FR-014, FR-015)

`current.CurrentOrganization` is a class with `get(request)` and `set(request, organization)`, and
`get_current_organization(request)` is the documented one-line wrapper FR-015 names. `get` returns
the organisation or `None`: none for a visitor
who is not signed in, the one whose primary key the session holds if the person still belongs to it
and it is active, otherwise their first active organisation by name. It stores nothing by reading.
`set` writes the session key after checking membership. A POST view `account_organization_switch`
calls it and returns to a `next` address that passes `url_has_allowed_host_and_scheme` with
`allowed_hosts={request.get_host()}` and `require_https=request.is_secure()`, otherwise to the
organisations page. A person who is not
a member changes nothing.

### Invitations (FR-009 to FR-012, FR-016, D3, D4, D10, D13, D18, D23, D24)

`backends.InvitationBackend` subclasses `ModelInvitation` and is used directly by the package's
pages, so no setting names it and no system check is needed. It serves no URLs, so
django-organizations' registration form is never reachable. Its `invite` creates the invitation
(reusing a pending one for the same address) and its `remind` sends it again, each inside
`transaction.atomic` with the email sent through `transaction.on_commit`, from `DEFAULT_FROM_EMAIL`
with no reply address, on the branded layout, with the absolute link to
`account_organization_invitation` built from the request. It does not call `ModelInvitation`'s own
email method. The inviter is named by full name, or email address when there is none.

The backend's `get_state(invitation, user)` is the one place that decides which page an invitation
shows: signed out, open for this person, for another address (with a flag for one held unconfirmed),
already a member, or unusable (accepted, its organisation deleted or inactive, or a guid that names
nothing). `holds_address(user, address)` is allauth's `has_verified_email` when allauth is installed
and the account's own email otherwise. Accepting re-reads the state inside `transaction.atomic`, locks
the invitation row and calls `invitation.activate(user)`, and an `IntegrityError` from a concurrent
accept shows the already-member state. An unconfirmed address is offered allauth's confirmation email.
A signed-out visitor is offered sign-up and sign-in with the invitation as `next`. The signed-out,
other-address and unusable states name neither the organisation, the inviter nor the invited address.

### Pages and routes

| Route (under the project's prefix) | Name | Who |
|---|---|---|
| `` | `account_organizations` | signed in |
| `create/` | `account_organization_create` | may create |
| `switch/` (POST) | `account_organization_switch` | signed in |
| `invitations/<uuid:guid>/` | `account_organization_invitation` | anyone |
| `<int:pk>/` | `account_organization` | member |
| `<int:pk>/rename/` | `account_organization_rename` | admin |
| `<int:pk>/invite/` | `account_organization_invite` | admin |
| `<int:pk>/invitations/<int:invitation_pk>/remind/` (POST) | `account_organization_remind` | admin |
| `<int:pk>/members/<int:user_pk>/role/` (POST) | `account_organization_member_role` | admin |
| `<int:pk>/members/<int:user_pk>/remove/` | `account_organization_member_remove` | admin |
| `<int:pk>/leave/` | `account_organization_leave` | member |
| `<int:pk>/handover/` | `account_organization_handover` | owner |
| `<int:pk>/delete/` | `account_organization_delete` | owner |

### The Account Center (FR-002)

`mvp_accounts/menus.py` inserts an `AccountEntry` for `account_organizations` into the Account group before API
tokens, which stays last, current on every page above but the invitation page. The overview card sits
before the API tokens card.
Both are drawn only when the name resolves, so a project that has not routed the pages gets neither.

### Demo (FR-020)

`demo/settings.py` installs `organizations` and names a create-access function that refuses one
seeded person. `demo/urls.py` holds a guarded `organization_urlpatterns` list that includes the pages
when `organizations` is installed, and `tests/urls_without_organizations.py` filters it out. A
"Working in" page reports `get_current_organization`. `seed_demo` seeds an organisation with an owner,
an admin, a member and pending invitations with fixed links, a person in two organisations, and a
person in none, finding organisations by name so running it twice changes nothing. The demo places
the switcher: a component of its own wraps the bar one with `hidden sm:block`, and the rows go in
the account menu.

### Documentation

Each story's documentation lands in the story that introduces the name (README section, CHANGELOG
fragment under `changelog.d/`, `CONTEXT.md` terms, the decision record). ADR 0007's status line reads
"accepted". The new record's number is the next free number on main when the pull request is marked ready.

## Story order

**Foundational → US1 → US2 → US3 → US4 → US5, one at a time in one working tree**, because every
story adds to the same `views.py`, `urls.py` and `tests/urls.py`.
