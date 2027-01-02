# Tasks — 006 Organisations

**Branch**: `006-organisations` · **Plan**: [plan.md](plan.md) · **Research**: [research.md](research.md) · **Spec**: [spec.md](spec.md)

Every task follows the red-green-refactor cycle of Article I. A task is done when its tests pass,
the tree is green, and the work is committed. Documentation for a public name lands in the task
that introduces it.

No name in any file starts with an underscore. Lines are at most 88 characters. No test asserts
wording, a CSS class, an icon or a width. Rows are found by `data-` attributes the templates carry,
forms by field name, messages by level, links by `href`. Templates use Cotton components, never
`{% include %}`, and follow *The look* in the plan. Every string is marked for translation.
A task never changes a test it did not write.

## Order

**Foundational → US1 → US2 → US3 → US4 → US5, one at a time, in one working tree** (plan, *Story
order*).

---

## Phase 1: Foundational

### Group 1

- [ ] T001 The test project's organisations, URLs and a project without them
- [ ] T002 Factories and a fixture for organisations, members, owners and invitations

### T001 — The test project's organisations, URLs and a project without them

**Files**: `demo/settings.py`, `demo/urls.py`, `tests/settings_without_organizations.py`,
`tests/urls_without_organizations.py`, `mvp_accounts/organizations/__init__.py`,
`mvp_accounts/organizations/urls.py`, `tests/test_organizations/__init__.py`,
`tests/test_organizations/test_install.py`

Research R10 to R13. `organizations` is added to `INSTALLED_APPS` in `demo/settings.py` (the demo
and the suite share one description of the shell). `demo/urls.py` gains a guarded
`organization_urlpatterns` list including `mvp_accounts.organizations.urls` under
`account/organizations/` when `organizations` is installed, exposed beside `assistant_urlpatterns`,
and `tests/urls_without_organizations.py` filters it out as `tests/urls_without_mcp.py` does. The
routes module starts with an empty `urlpatterns`. `settings_without_organizations` removes
`organizations` and uses that urlconf. Tests: the app loads, `makemigrations --check` is clean for
`organizations`, and a project with neither starts.

### T002 — Factories and a fixture for organisations, members, owners and invitations

**Files**: `tests/factories.py`, `tests/conftest.py`, `tests/test_conftest.py`

Research R10, R11. `OrganizationFactory` (a name; the owner is made with `create_organization`, through
a factory_boy post-generation hook, not by overriding a private method) and `InvitationFactory` (an
address, an inviter, an optional `invitee`), and one fixture that builds an organisation with an owner,
an admin and a member and returns them by role. The existing user factory and its email-address
handling are reused. A test proves the fixture's roles.

---

## Phase 2: User Story 1 — A developer turns on organisations and uses them in their own views (P1)

Issue: #73. Delivers FR-002 to FR-005, FR-007, FR-015, FR-016, FR-019, FR-020 (its part), FR-022.

### Group 1

- [ ] T003 [US1] Who may create, and the current organisation
- [ ] T004 [US1] The organisations page, its route, its Account Center entry and card
- [ ] T005 [US1] The extra and a project without django-organizations

### T003 — Who may create, and the current organisation

**Files**: `mvp_accounts/organizations/access.py`, `current.py`, `tests/access.py`,
`tests/test_organizations/test_access.py`, `tests/test_organizations/test_current.py`, `README.md`,
`changelog.d/20270101_100000_organisations.md`

Plan *Creating and the setting*, *The current organisation*. `access.may_create_organizations(user)`
as `tokens/access.py`, setting `MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS` (D17): false for a visitor
without asking the function, true when unset or `None`, else the truth of its answer, `ImportError`
when the path does not import. `current.CurrentOrganization` with `get(request)` and
`set(request, organization)`, and `get_current_organization(request)` as its wrapper, with
django-organizations imported inside the methods and the lookup `Organization.active.get_for_user`.
Tests: no session and one organisation, first by name with two, a stored one the person still
belongs to, a stored one they left, were removed from, or that was deleted or made inactive, a
visitor, a person in none, setting the current to one they do not belong to changes nothing.
FR-015 and US1 scenarios 5 and 6 (the access half). The README and the CHANGELOG fragment quote the
setting, the function and the class in the same task, so the documentation check is green at the
group's exit; T007 completes the README.

### T004 — The organisations page, its route, its Account Center entry and card

**Files**: `mvp_accounts/organizations/urls.py`, `views.py`, `mvp_accounts/menus.py`,
`mvp_accounts/templates/mvp_accounts/organizations/list.html`,
`mvp_accounts/templates/mvp/account/overview.html`,
`tests/test_organizations/test_views.py`, `tests/test_organizations/test_urls.py`,
`tests/test_menus.py`

Plan *Pages and routes* (the list only), *The Account Center*, *The look*. A signed-in page (a
visitor is sent to sign in) listing the person's active organisations with their role and member
count, ordered by name, in one query however many organisations (testing standard section 5), and the
empty state. It offers no actions yet: each later task adds the link to its own route with its test.
The entry in the Account group before API tokens (which stays last), whose `pages` name every planned view name except
the invitation and switch routes; the overview card before the tokens card, both only when
`account_organizations` resolves and the person is signed in. Tests: the list shows only the
person's own, with role and count per row, the empty state, the entry and card with the URLs included
and neither without them (US1 scenarios 1, 3 and 7), with allauth absent too (`settings_without_allauth`),
a fixed query count, and one sweep test that reverses every GET route in `mvp_accounts.organizations.urls`
(the set comes from the URLconf) and asserts the entry is selected on each, which later routes join
as they land.

### T005 — The extra and a project without django-organizations

**Files**: `tests/test_without_organizations.py`, `tests/test_organizations/test_install.py`

FR-003, FR-004, US1 scenario 2, SC-006. A subprocess test like `tests/test_without_mcp.py`, with
`settings_without_organizations`, asserting the package imports, the Account Center renders and
builds its menu, and nothing about organisations appears. A test that importing
`mvp_accounts.organizations.access` and `current` does not import `organizations`. A test reads the
extra in `pyproject.toml` and asserts it is bounded to one major version.

### Group 2

- [ ] T006 [US1] The demo's organisations
- [ ] T007 [US1] The decision record, CONTEXT.md, README and CHANGELOG

### T006 — The demo's organisations

**Files**: `demo/settings.py`, `demo/access.py`, `demo/views.py`, `demo/urls.py`, `demo/menus.py`,
`demo/templates/demo/working_in.html`, `demo/management/commands/seed_demo.py`,
`tests/test_demo.py` (new tests only)

Plan *Demo*. A create-access function refusing people whose email ends `@students.example.com`
(named in `demo/settings.py`), a "Working in" page reporting `get_current_organization` with its menu
entry, and `seed_demo` extended: organisation "Greenfield School" with an owner, an admin, a member
and two pending invitations with fixed `guid`s, a person in two organisations, a person in none, and a
student who may not create organisations, all found by name so two runs seed the same rows. Tests: the
demo pages render for each seeded person, the seed is idempotent.

### T007 — The decision record, CONTEXT.md, README and CHANGELOG

**Files**: `docs/adr/0009-organisations-leaving-handover-current-and-joining.md` (the number is the next
free on main when the pull request is marked ready), `docs/adr/README.md`,
`docs/adr/0007-organisations-come-from-django-organizations.md`, `CONTEXT.md`, `README.md`,
`changelog.d/20270101_100000_organisations.md`

FR-017 to FR-019, FR-022. The constitution is amended already in this branch. The record names leaving,
handing over, the current organisation and switching, and joining after sign-up, why each is built
here, what would make it worth revisiting, and that django-organizations' issue tracker was searched
on 2027-01-01 and holds no issue for them; ADR 0007's status reads "accepted". `CONTEXT.md` defines
organisation, member, owner, admin, invitation and current organisation. The README section covers
turning organisations on (the extra, the app, migrations, the URLs), that the package sets no
django-organizations setting, the create-access setting, getting the current organisation in a
view, that a role grants nothing in the project, that sign-up may leave the person to confirm the
address and reopen the link, that an organisation whose owner's account was deleted has no owner
until it is deleted, that the invite and remind routes are not rate-limited by the package, and that
paying for places is django-mvp-payments'. The CHANGELOG fragment records the feature. The pages are
documented as each story lands, in that story's last task.

---

## Phase 3: User Story 2 — A person creates an organisation and invites people to it (P1)

Issue: #74. Delivers FR-001 (its part), FR-006 (its part), FR-008, FR-009, FR-021 (its part).

### Group 3

- [ ] T008 [US2] Creating an organisation
- [ ] T009 [US2] The organisation's page
- [ ] T010 [US2] Inviting, and the invitation email
- [ ] T011 [US2] Reminding an invitee
- [ ] T012 [US2] Renaming and deleting the organisation

### T008 — Creating an organisation

**Files**: `mvp_accounts/organizations/forms.py`, `views.py`, `urls.py`,
`mvp_accounts/templates/mvp_accounts/organizations/create.html`,
`mvp_accounts/templates/mvp_accounts/organizations/list.html`,
`mvp_accounts/templates/mvp/account/overview.html`,
`tests/test_organizations/test_forms.py`, `tests/test_organizations/test_views.py`

Plan *Creating and the setting*, D12. One field, the name (required, at most the model's length, no
control characters, with an error code); `create_organization(user, name)`. Refused with 403 on GET and
POST when the setting says no (US1 scenario 6). The list page offers Create only when
`may_create_organizations` holds, with its `href` asserted both ways. Redirect to the new
organisation's page once T009 lands (until then to the list) with a success message. Names need not
be unique. US2 scenario 1.

### T009 — The organisation's page

**Files**: `mvp_accounts/organizations/views.py`, `urls.py`,
`mvp_accounts/templates/mvp_accounts/organizations/detail.html`,
`mvp_accounts/templates/mvp_accounts/organizations/list.html`,
`tests/test_organizations/test_views.py`

Plan *Who may do what*, *The look*. The base view: login required, lookup through
`Organization.active.get_for_user` (404 otherwise, D16), admin and owner guards, the owner predicate
that reads a missing owner record as nobody (D22). The page lists members with each role (the owner
first, then admins, then members, then by name) and marks the row that is the person looking; owners
and admins also see the pending invitations card (none drawn when nothing is pending); the title row
has a "more" menu that is empty of entries until the tasks that add them. Rows carry `data-`
attributes for the member and the invitation. Each row of the list page links here. One query per
list. Tests: a member sees all members and roles and no invitations, an admin sees the invitation
card, a non-member and a superuser who is not a member get 404, a visitor is sent to sign in, the
marked row, an organisation whose owner's account was deleted renders for a remaining member (200).
One sweep test walks every pattern in `mvp_accounts.organizations.urls` that takes `pk`, requests each
by GET and by POST as a signed-in non-member and as a superuser non-member, asserts 404, that the
organisation's name is absent from the body and that no row changed; routes added later join it
automatically (SC-003). US4 scenarios 1 and 7.

### T010 — Inviting, and the invitation email

**Files**: `mvp_accounts/organizations/backends.py`, `forms.py`, `views.py`, `urls.py`,
`mvp_accounts/templates/mvp_accounts/organizations/invite.html`,
`mvp_accounts/templates/mvp_accounts/organizations/detail.html`,
`mvp_accounts/templates/mvp_accounts/email/organization_invitation.html`,
`mvp_accounts/templates/mvp_accounts/email/organization_invitation.txt`,
`tests/test_organizations/test_backends.py`, `tests/test_organizations/test_forms.py`,
`tests/test_organizations/test_views.py`

Plan *Invitations*, R13, D13, D23, D24. `InvitationBackend.invite(request, organization, address,
sender)` creates the invitation (lower-cased, trimmed address) and sends one multipart email on commit
through the branded layout, from `DEFAULT_FROM_EMAIL` with no reply address, with the absolute link to
`account_organization_invitation`, the inviter's name (full name, else email address) and the
organisation's name. It serves no URLs. The invite form takes an address and refuses one already held
by a member (case-insensitive, by the member's account email or allauth address) with a form error and
sends nothing. An address already invited and still pending reuses that invitation and sends its email
again. Admin only; a member gets 403. The title row's Invite action and the pending invitation rows
on the organisation's page are drawn here, with the link's `href` asserted. Tests: the email's recipient,
sender, empty reply address and the link it carries (captured on commit), the invitation listed as
pending, the member-address refusal, the repeat, the guard, a failed send leaves no invitation row.

### T011 — Reminding an invitee

**Files**: `mvp_accounts/organizations/backends.py`, `views.py`, `urls.py`,
`mvp_accounts/templates/mvp_accounts/organizations/detail.html`,
`tests/test_organizations/test_views.py`

POST only, admin only; the invitation must belong to the organisation and be pending (else 404). Sends
the same email again on commit, leaves the invitation unchanged (same `guid`, still pending), message
on success; each pending row carries the reminder button. US2 scenario 3 and 5.

### T012 — Renaming and deleting the organisation

**Files**: `mvp_accounts/organizations/forms.py`, `views.py`, `urls.py`,
`mvp_accounts/templates/mvp_accounts/organizations/rename.html`,
`mvp_accounts/templates/mvp_accounts/organizations/delete.html`,
`mvp_accounts/templates/mvp_accounts/organizations/detail.html`,
`tests/test_organizations/test_forms.py`, `tests/test_organizations/test_views.py`, `README.md`,
`changelog.d/20270101_100000_organisations.md`

Rename: admin, name only (the same form as creating), every member sees it; a member gets 403 on GET
and POST. Delete: owner only, on its own confirmation page, POST deletes; members stop belonging and
pending invitations are gone (their links answer as unusable once T013 lands). An admin is neither
offered nor allowed to delete (403). Rename and Delete join the "more" menu, delete last, with `href`
asserted. US2 scenarios 5 to 7. README and CHANGELOG fragment cover creating, inviting, reminding,
renaming and deleting.

---

## Phase 4: User Story 3 — A person joins an organisation they were invited to, and can leave it (P1)

Issue: #75. Delivers FR-010 to FR-012.

### Group 4

- [ ] T013 [US3] The invitation page and accepting
- [ ] T014 [US3] Signed-out visitors: sign up and sign in, back to the invitation
- [ ] T015 [US3] Leaving an organisation

### T013 — The invitation page and accepting

**Files**: `mvp_accounts/organizations/backends.py`, `views.py`, `urls.py`,
`mvp_accounts/templates/mvp_accounts/organizations/invitation.html`,
`tests/test_organizations/test_backends.py`, `tests/test_organizations/test_views.py`

Plan *Invitations*, D4, D10, D18, D19, D20, D23. `InvitationBackend.get_state` and `holds_address`
(allauth's `has_verified_email` when installed, the account's email otherwise). The page for each
signed-in state (GET shows it with status 200, an unusable one with 410: accepted, organisation gone
or inactive, or a guid that names nothing); each state carries a `data-state` attribute and the
other-address, unusable and signed-out states name neither the organisation, the inviter nor the invited
address. Accept by POST only: re-checks the state, locks the row in a transaction, `activate(user)`,
catches a concurrent `IntegrityError` as the already-member state, redirects to the organisation's
page with a message. A second POST changes nothing. A person holding the address unconfirmed is shown
the unconfirmed variant with a button that sends allauth's confirmation email and a link to the email
page, and cannot accept even by POST. A member who opens an open invitation is told so and it stays
pending. "Not now" is a link to the Account Center. Tests: each state by `data-state`, accepting makes
a member with the member role and marks the invitation used, the wrong and the unconfirmed address
cannot accept even by POST, an accepted, a deleted-organisation, an inactive-organisation and an unknown
link answer 410, the same person twice, a case-different address, the holds-address rule with
allauth reported absent (the account's own email), two organisations inviting one person, and
the absence of the organisation's name, inviter and address in the three named states. US3
scenarios 1, 4, 5, 6 and the edge cases; FR-010.

### T014 — Signed-out visitors: sign up and sign in, back to the invitation

**Files**: `mvp_accounts/organizations/views.py`,
`mvp_accounts/templates/mvp_accounts/organizations/invitation.html`,
`tests/test_organizations/test_views.py`

Plan *The look* (the invitation page). Signed out: the page on the entrance layout with Sign up first
and Sign in, each a link to allauth's page with `next` set to the invitation, or the project's
`LOGIN_URL` with `next` when allauth is absent. django-organizations' registration form is never
reachable: a test that no route of the suite's URLs names it. Tests: the two links' `href` in both
settings, a test that signs up through allauth's own view with `next`, arrives at the invitation signed
in with the address unconfirmed, follows allauth's confirmation link from `mail.outbox`, reopens the
invitation and accepts it, ending a member (SC-002); sign-in likewise (US3 scenarios 2 and 3).

### T015 — Leaving an organisation

**Files**: `mvp_accounts/organizations/views.py`, `urls.py`,
`mvp_accounts/templates/mvp_accounts/organizations/leave.html`,
`mvp_accounts/templates/mvp_accounts/organizations/leave_owner.html`,
`mvp_accounts/templates/mvp_accounts/organizations/detail.html`,
`tests/test_organizations/test_views.py`, `README.md`, `changelog.d/20270101_100000_organisations.md`

A non-owner member confirms on a page and POST removes them (`remove_user`); it is gone from their
list and, when it was their current, their current moves on. The owner's page says to hand ownership
over or delete first, with a link to delete (the hand-over link joins in T018), and POST does nothing;
the owner stays the owner. A non-member gets 404. Leave joins the "more" menu with `href` asserted.
US3 scenarios 7 and 8, US5 scenario 5 (the leave half). README and CHANGELOG cover accepting and
leaving.

---

## Phase 5: User Story 4 — The owner or an admin manages the members (P2)

Issue: #76. Delivers FR-013 and the rest of FR-006.

### Group 5

- [ ] T016 [US4] Changing a member's role
- [ ] T017 [US4] Removing a member
- [ ] T018 [US4] Handing over ownership

### T016 — Changing a member's role

**Files**: `mvp_accounts/organizations/views.py`, `urls.py`, `forms.py`,
`mvp_accounts/templates/mvp_accounts/organizations/detail.html`,
`tests/test_organizations/test_views.py`

POST only, admin only; the form takes `role` (`admin` or `member`). Applies at once. The member is
looked up in this organisation's own memberships: a `user_pk` from another organisation is a 404 and
no row changes in either. Nobody changes the owner's role, and nobody else's role moves (US4 scenarios
2 and 4). A member cannot. The row's menu offers the opposite role.

### T017 — Removing a member

**Files**: `mvp_accounts/organizations/views.py`, `urls.py`,
`mvp_accounts/templates/mvp_accounts/organizations/remove_member.html`,
`mvp_accounts/templates/mvp_accounts/organizations/detail.html`,
`tests/test_organizations/test_views.py`

Confirmation page then POST (`remove_user`), admin only. The member is looked up in this
organisation's own memberships (404 for another's `user_pk`, no row changed). The owner cannot be
removed, and neither can the person themselves here (they leave instead). A person removed can be
invited again. The page identifies the member by their email. US4 scenarios 3 and 4; US5 scenario 5
(the removal half).

### T018 — Handing over ownership

**Files**: `mvp_accounts/organizations/forms.py`, `views.py`, `urls.py`,
`mvp_accounts/templates/mvp_accounts/organizations/handover.html`,
`mvp_accounts/templates/mvp_accounts/organizations/leave_owner.html`,
`mvp_accounts/templates/mvp_accounts/organizations/detail.html`,
`tests/test_organizations/test_forms.py`, `tests/test_organizations/test_views.py`, `README.md`,
`changelog.d/20270101_100000_organisations.md`

Owner only (an admin gets 403). A form with one field, a Tom Select of the other members by name
(`mvp_forms.widgets.TomSelect`), whose media the page renders. POST, in `transaction.atomic`, makes
them an admin if they were not, calls `change_owner`, and the former owner stays an admin. An
organisation with no other member shows the page without the form and offers deleting. A chosen value
that is not a member is refused. The hand-over link joins the "more" menu and the owner's leave page.
US4 scenarios 5 and 6. README and CHANGELOG cover managing members and handing over.

---

## Phase 6: User Story 5 — A person switches between their organisations (P2)

Issue: #77. Delivers FR-014.

### Group 6

- [ ] T019 [US5] The switch view and the switcher components
- [ ] T020 [US5] The demo places the switcher; README

### T019 — The switch view and the switcher components

**Files**: `mvp_accounts/organizations/views.py`, `urls.py`,
`mvp_accounts/templatetags/mvp_accounts_organizations.py`,
`mvp_accounts/templates/cotton/mvp_accounts/organizations/switcher.html`,
`mvp_accounts/templates/cotton/mvp_accounts/organizations/switcher_rows.html`,
`tests/test_organizations/test_views.py`,
`tests/test_templatetags/test_mvp_accounts_organizations.py`

Plan *The current organisation*, *The look* (the switcher). A POST view that sets the current
organisation after checking membership and returns to `next` when it passes
`url_has_allowed_host_and_scheme` (with the request's host and scheme), else to the organisations
page; a non-member changes nothing (US5 scenario 6). A template tag giving a component the current
organisation, the person's organisations and whether they may create one. The navigation bar
component and the account-menu rows draw nothing for a visitor or a person in none (US5 scenario 4).
Tests: the component names the current organisation and lists the others with a form posting to the
switch view, a switch persists across pages and through `get_current_organization` (SC-005), an
unsafe `next` is ignored, the first-by-name start, the tag in a project without django-organizations
draws nothing and raises nothing.

### T020 — The demo places the switcher; README

**Files**: `demo/settings.py`, `demo/templates/cotton/demo/organization_switcher.html`, the demo's
sidebar footer override, `tests/test_demo.py` (new tests only), `README.md`,
`changelog.d/20270101_100000_organisations.md`

The demo's navigation bar lists a component of its own that wraps the package's bar switcher and
hides it on a phone, and the account menu carries the package's rows. Tests: the seeded person in two
organisations sees both placements on a page; the person in none sees neither. README section on
placing the components (the setting, the wrapper for hiding it on a phone, the rows slot).

---

## Phase 7: Review fixes

### Group 7

- [ ] T022 [US5] The current organisation's order is tested, and the switcher reads the database once per page
- [ ] T023 [US3] A visitor who opens an unusable invitation link sees only that it cannot be used
- [ ] T024 [US3] Accepting works on every database, and an organisation with no members cannot be joined
- [ ] T025 [US4] A member who leaves or is removed takes their pending invitations with them
- [ ] T026 [US2] Inviting counts confirmed addresses only, and an organisation's name refuses direction-override characters
- [ ] T027 [US1] The README and the demo's tests say what is true
- [ ] T028 [US3] The owner's leave page keeps its buttons inside the card on a phone

### T022 — The current organisation's order is tested, and the switcher reads the database once per page

**Files**: `tests/test_organizations/test_current.py`, `tests/test_components/test_organization_switcher.py`,
`tests/test_templatetags/test_mvp_accounts_organizations.py`, `mvp_accounts/templatetags/mvp_accounts_organizations.py`

Every fixture creates "Alpha" before "Beta", so creation order and name order agree and ordering by
primary key would pass. In each of the three fixture pairs, and in one fallback test with a third
organisation, create "Beta" before "Alpha". The repaired tests must fail under an `order_by("pk")`
mutation (FR-014, US5 scenarios 3 and 5). The switcher tag's result is kept on the request on its
first call, so the bar, the rows and the demo's wrapper share one read; a test compares the queries of
a request with one organisation against one with several.

### T023 — A visitor who opens an unusable invitation link sees only that it cannot be used

**Files**: `mvp_accounts/templates/mvp_accounts/organizations/invitation.html`,
`tests/test_organizations/test_views.py`

The signed-out branch draws the sign-in prompt whatever the state, with an empty address in an unusable
one. It draws the prompt only for the signed-out state, and otherwise the same "can no longer be used"
paragraph the signed-in card shows (D31). A test that an anonymous GET of an unusable link has no link
to sign in or sign up, found through `data-state` and the absence of those links, fails against the
current template.

### T024 — Accepting works on every database, and an organisation with no members cannot be joined

**Files**: `mvp_accounts/organizations/backends.py`, `tests/test_organizations/test_backends.py`

`select_for_update(of=("self",))` with `.first()` cannot be compiled on MariaDB or Oracle. The lock asks
for `of` only where the connection's `has_select_for_update_of` feature is true, and reads the invitation
with `get(guid=…)` caught on `DoesNotExist`. An invitation to an organisation with no members left is
unusable (`get_state`), so accepting never makes a stranger its owner (D43). Tests: the unusable state,
and the lock's query compiled against a connection whose feature is off.

### T025 — A member who leaves or is removed takes their pending invitations with them

**Files**: `mvp_accounts/organizations/views.py`, `tests/test_organizations/test_views.py`

An admin who is removed or leaves can rejoin through invitations they sent earlier, by adding the
invited address to their own account and accepting (D10, D8). Inside the existing `transaction.atomic()`
of the leave and remove views, the organisation's pending invitations sent by the departing person are
deleted (D42). Tests: after removing, and after leaving, those invitations are gone and another admin's
are not.

### T026 — Inviting counts confirmed addresses only, and an organisation's name refuses direction-override characters

**Files**: `mvp_accounts/organizations/forms.py`, `tests/test_organizations/test_forms.py`,
`tests/test_organizations/test_views.py`, `README.md`

`InviteForm.is_held_by_a_member` filters allauth's addresses without `verified=True`, so an unconfirmed
address on a member's account blocks inviting it, while accepting needs a verified one. It counts
verified addresses only, and its docstring and the README sentence say so. `OrganizationForm.clean_name`
also refuses U+202A to U+202E and U+2066 to U+2069, with the same error code. Tests: an unconfirmed
member address gets the invitation (302 and one pending invitation), and each refused character.

### T027 — The README and the demo's tests say what is true

**Files**: `README.md`, `tests/test_demo.py`, `docs/adr/0009-organisations-leaving-handover-current-and-joining.md`

Delete the README sentence about subclassing `CurrentOrganization` through `session_key`: nothing in the
package honours a subclass. The Quickstart bullet on accepting says that with allauth the address must be
verified and that without allauth the account's own email is trusted as it stands, so a project without
allauth that wants invitations verifies that field itself. One sentence in "Join an organisation": do not
route django-organizations' own invitation or registration URLs beside this package, because they accept
the same invitations with no address check. State that the pages need a user model with
`get_full_name()` and an email address. Say that removing or leaving withdraws the person's pending
invitations. Delete `test_the_bar_is_hidden_on_a_phone_and_the_rows_are_not` in `tests/test_demo.py`: it
pins a project template's classes (testing standard section 1). The decision record's "Revisit if" says
a person removed can be invited again.

### T028 — The owner's leave page keeps its buttons inside the card on a phone

**Files**: `mvp_accounts/templates/mvp_accounts/organizations/leave_owner.html`

Found at the look check at 390 wide: the three buttons ran past the card's edge. They sit in a wrapping row in the card's body, as the other pages' buttons do.
