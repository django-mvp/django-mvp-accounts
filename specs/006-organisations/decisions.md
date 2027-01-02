# Decisions — 006 Organisations

The reading below was put to the maintainer on 2026-11-08 and confirmed as written, including the
three suggestions it carried: handing over ownership, reminding invitees, and a way for a view to
get the current organisation. Each place the issue was silent is recorded here with the reading
chosen.

## D1 — Roles are django-organizations' own

One owner, then admins and members. The owner is also an admin. No further roles, because a role
here only says who runs the organisation (Article XIV), and django-organizations already models
exactly that.

**ADR:** docs/adr/0007-organisations-come-from-django-organizations.md

## D2 — Every signed-in person may create an organisation, unless the project says otherwise

The same shape as `MVP_ACCOUNTS_API_TOKEN_ACCESS` in FS-005: one setting naming a function of the
project's. A school site may want only teachers to create classes.

**ADR:** none - the same shape as the API tokens setting, which needed none.

## D3 — An invitee without an account signs up through the site's own sign-up

django-organizations' model-tracked invitations route a person who is not signed in to its own
registration form, which creates the account itself. That would bypass allauth's sign-up, its email
verification and social sign-in, and draw a form this package would have to style and keep in step
with allauth. The invitation instead sends the person to sign in or sign up, and brings them back to
the invitation afterwards.

**ADR:** docs/adr/0009-organisations-leaving-handover-current-and-joining.md

## D4 — Only the invited address can accept an invitation

django-organizations lets any signed-in person who opens an invitation link accept it, apart from
the person who sent it. A forwarded or leaked link would then admit whoever holds it. Accepting is
limited to a signed-in person whose account holds the invited address. Someone invited at one
address who signs up with another adds the invited address to their account first, or is invited
again. This is the reading most open to veto: it trades a little convenience for knowing who joins.

**ADR:** docs/adr/0009-organisations-leaving-handover-current-and-joining.md

## D5 — The current organisation lasts for the browser session

Not saved to the account, so it needs no model (ADR 0007). On a fresh sign-in the person starts in
their first organisation by name, which is stable and needs nothing remembered.

**ADR:** docs/adr/0009-organisations-leaving-handover-current-and-joining.md

## D6 — The owner cannot leave, and handing over ownership is built here

django-organizations has `change_owner()` and no page for it. Without one, an owner could never
leave, so the reading includes a handover page. The former owner stays on as an admin, since
removing them is a separate, deliberate step any admin can take.

**ADR:** docs/adr/0009-organisations-leaving-handover-current-and-joining.md

## D7 — Parts built here need a decision record

Leaving, handing over ownership, the current organisation and switching, and joining after the
site's own sign-up are features django-organizations does not have. Article XII asks for each to be
recorded under `docs/adr/` (FR-018). Searched upstream on 2027-01-01: django-organizations' issue
tracker holds no issue for any of them. The maintainer chose to build them here, and the decision
record says so. Article XII's "with the upstream issue linked" is amended accordingly, with Article
XIV's list of what the package presents (FR-022).

**ADR:** docs/adr/0009-organisations-leaving-handover-current-and-joining.md

## D8 — Withdrawing and expiring invitations are left out

django-organizations has neither. The issue does not ask for them, and an invitation that is never
accepted does no harm.

**ADR:** none - the omission changes no structure and is a scope line in the specification.

## D9 — A seat limit and a cap on organisations per person are a later feature

The maintainer decided they belong in the package. The only specification approved is this one, which
has neither, so they are built separately, on top of this feature, and tracked as issue 147.

**ADR:** none - a scope line, tracked as an issue.

## D10 — An invitation is accepted by a verified address

D4 limits accepting to a person whose account holds the invited address. With django-allauth, an
address the person has added but not confirmed proves nothing: anyone who holds a leaked link could
register the invited address unconfirmed and join. The address must be verified. The invitation page
tells a person who holds the address unconfirmed to confirm it, offers to send the confirmation
email, and points to the email page. A person who signs up from an invitation therefore returns to it
and, where the site does not verify addresses at sign-up, confirms before accepting. US3 scenario 2
says so.
Without allauth, the account's own email address is the one held.

**ADR:** docs/adr/0009-organisations-leaving-handover-current-and-joining.md

## D11 — The switcher is placed by the project

FR-014 said every page MUST show it, which the package cannot guarantee in a project's shell. It
provides the navigation bar component and the account menu rows, and the demo places them: the bar
component is hidden on a phone, the rows sit in the account menu. The README explains placing them.

**ADR:** docs/adr/0009-organisations-leaving-handover-current-and-joining.md

## D12 — The package ships its own create and invite forms

django-organizations' create form asks for an owner's email and invites that person, and its add
form does not work with model-tracked invitations. Article XII prefers overriding a template, which
does not do here, so the package has a form for naming an organisation (the creator becomes the
owner) and a form for inviting an email address, both over django-organizations' own model methods.

**ADR:** none - a form is a detail of the pages, which ADR 0007 already settles.

## D13 — The invitation backend is this package's, and no setting names it

The package provides a backend, a subclass of django-organizations' model-tracked one, that creates
invitations, sends them and reminders on the site's branded email layout, links to the package's
invitation page, and decides what an invitation's state is for a person. Its own pages use it
directly, so the package sets no django-organizations setting and needs none (FR-016), and no system
check is needed. It sends from `DEFAULT_FROM_EMAIL` with no reply address, and names the inviter by
full name, or by email address when there is no name.

**ADR:** none - a class the pages use directly, with no setting to keep stable.

## D14 — Code layout

The pages live in the subpackage `mvp_accounts/organizations/`, which is not an app, and are
installed through the `organizations` extra (`django-organizations>=2.7,<3`), as ADR 0007 decided.

**ADR:** none - ADR 0007 already settles the layout.

## D15 — Where the Organisations entry sits

In the Account Center's Account group, before the API tokens entry, which stays last, and a card
before the API tokens card, both drawn only when the organisations page is routed.

**ADR:** none - the place of one menu entry.

## D16 — A person who is not a member gets "not found"

django-organizations answers a non-member with a 403 that names the organisation, which tells them
it exists. Every organisation page here looks the organisation up among the person's own and answers
404 when it is not there, a superuser included, so SC-003 holds. A member who lacks the role for a
page gets 403, since they already know the organisation exists.

**ADR:** none - an access rule the tests assert.

## D17 — The create-access setting is `MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS`

It has the shape of the API tokens setting: a dotted path to a function taking the user, unset
meaning every signed-in person. The name says it limits creating, so a later setting about seats has
its own.

**ADR:** none - the same shape as the API tokens setting.

## D18 — An invitation link that cannot be used says so, whatever the reason

An accepted invitation, a deleted organisation and a link that names nothing all show the same page
with status 410, so the link reveals nothing about which it was. An invitation for someone who is
already a member is the exception, and says so.

**ADR:** none - a page's behaviour the tests assert.

## D19 — Declining records nothing

The invitation page offers "Not now", which leaves the invitation pending and returns to the Account
Center. The spec's "decline or ignore" (US3 scenario 6) needs no record, and django-organizations
has none to write.

**ADR:** none - nothing is recorded, so nothing to keep stable.

## D20 — Where the person is sent after accepting

To the organisation's page, with a message. django-organizations' own redirect is not used.

**ADR:** none - a redirect.

## D21 — Invitation and reminder emails are not rate-limited by the package

US2 scenario 3 requires a reminder to send the email again and gives no bound, and inviting any
address is the feature. The package adds no cooldown. The README tells a project to rate-limit
the invite and remind routes if it is exposed to people it does not trust.

**ADR:** none - documented in the README as a limit, not a structure.

## D22 — An organisation whose owner's account was deleted has no owner

Deleting an account cascades through django-organizations past the guard that protects the owner's
membership, leaving an organisation with no owner record. The package reads that as nobody being the
owner: its pages keep working for the members, and only deleting and handing over ownership, which are
the owner's alone, are unavailable. The README says so (spec, edge cases).

**ADR:** none - documented in the README as a limit, not a structure.

## D23 — Pages that serve a link hold back names

An invitation page for someone signed out, for another address, or that can no longer be used names
neither the organisation nor who invited nor the invited address. Only the open state and a
member's own page do. A person who holds the invited address unconfirmed is shown that address, which
is theirs.

**ADR:** none - a rule for three pages the tests assert.

## D24 — Emails go out after the write commits

Creating an invitation and sending its email happen in one atomic block, with the email sent on
commit. Handing over ownership is atomic.

**ADR:** none - applies the repository's Django standard on emails and writes.

## D25 — The test factory makes the owner through `add_user`

**Decision:** `OrganizationFactory` builds the organisation as any model factory does, and a
post-generation hook adds the owner with the organisation's own `add_user`, which makes the first
person added its owner and an admin.

**Why:** `create_organization` makes the organisation itself, so it cannot follow an organisation
the factory has already built, and a factory that overrides `_create` breaks the rule against
underscore names. `add_user` stores exactly what `create_organization` stores: an admin membership
and the owner record pointing at it.

**Revisit if:** django-organizations changes which person `add_user` makes the owner.

**ADR:** none - a test helper's construction.

## D26 — The Account group without allauth holds organisations and API tokens

`tests/test_without_allauth.py` pinned the Account group of a project without allauth to the API
tokens entry alone. Organisations are routed there too (US1 scenario 4), so the group holds
`organizations` then `api_tokens`, and the assertion says so. The test is renamed to say what it
checks.

**ADR:** none — a test follows a behaviour the specification sets.

## D27 — The demo's organisations

**Decision:** `seed_demo` makes Greenfield School (owner `staff.user`, admin `super.user`, member
`regular.user`, two pending invitations with fixed `guid`s) and a second organisation owned by
`regular.user`, so that person belongs to two. `social.user` belongs to none. A sixth account,
`student.user@students.example.com`, has the demo password, an unconfirmed address and no
organisation, and the demo's create-access function, `demo.access.not_a_student`, refuses an
address at `students.example.com`. Organisations are found by name and invitations by `guid`, so a
second run changes no row, and the seed runs only when django-organizations is installed. The
"Working in" page and its route are inside the same guard as the organisation routes. The suite's
settings delete the create-access setting, as they delete the API tokens one.

**Why:** the spec asks for each state to be tried in a browser, and a name or a `guid` is what a
second run can find. A person already in the organisation keeps the role they were given there,
since the seed adds a person only when they do not belong. The student's address is left
unconfirmed because the demo's optional verification still signs them in, and it shows a person
the sign-up leaves to confirm.

**Revisit if:** a later story needs more seeded states, such as an organisation with no other
member for the handover page, which would be another name here.

**ADR:** none - seed data and a demo setting decide no structure for the package.

## D28 — The display name helper lives in `mvp_accounts/utils.py`

**Decision:** `get_display_name(user)` returns a person's full name, or their email address when
they have none. It sits in `mvp_accounts/utils.py`, not in the organisations subpackage.

**Why:** the organisation page and the invitation email both name people this way. A module called
`utils.py` inside `mvp_accounts/organizations/` is found by the type checker under the same dotted
name as django-organizations' own `organizations.utils`, and it stops with "source file found twice".

**Revisit if:** the subpackage is renamed, or a second helper of the package's pages needs a home.

**ADR:** none - a helper's location decides no structure for the package.

## D29 — An invitation's email is prepared in the transaction and sent when it commits

**Decision:** `InvitationBackend.invite` creates or reuses the pending invitation and renders the
email inside one `transaction.atomic()` block, and sends it with `transaction.on_commit`. An email
that cannot be rendered rolls the invitation back. A mail server that refuses the message after the
commit leaves the invitation pending, so the reminder sends it again.

**Why:** sending inside the block would email people about an invitation a rollback then removes,
which D24 rules out. Rendering inside it catches the failures the package controls.

**Revisit if:** a project wants a send that fails to be reported to the person who invited.

**ADR:** none - this applies D24.

## D30 — The invitation route answers "not found" until its page is built

**Decision:** `account_organization_invitation` is routed with a view that answers 404 for every
link, so the invitation email has an address to point at. The page that answers it replaces the
view.

**Why:** the email carries the route's absolute address, and reversing it needs the name to exist.
A 404 names neither the organisation nor the inviter.

**Revisit if:** the invitation page is built differently from the plan.

**ADR:** none - a placeholder decides no structure.

## D31 — The invitation page has six states, and a dead link answers the same to everyone

**Decision:** `InvitationBackend.get_state` returns `signed_out`, `open`, `unconfirmed`,
`other_address`, `member` or `unusable`. The address held unconfirmed is a state of its own, not a
flag on `other_address`. An invitation that cannot be used answers 410 before anything else is
asked, so a visitor who is not signed in sees it too, rather than being offered a sign-up that
leads nowhere. Accepting is `InvitationBackend.accept`, which reads the state again inside a
transaction and reads a concurrent `IntegrityError` as `member`. One template draws the page: the
entrance layout for a visitor, and the account layout, whose `content` block the page wraps, for a
signed-in person.

**Why:** a state of its own keeps the page's branches to a name each, and the unconfirmed person's
page names an address that is theirs while the other-address page names nothing. A link that is
dead for one person is dead for all, and says so the same way.

**Revisit if:** a project wants a person to be able to decline an invitation, which would need a
record D19 decided against.

**ADR:** none - this applies D10, D18 and D23.

## D32 — The "more" menu is drawn for every member, and Leave is in it

**Decision:** The menu beside the organisation's title is drawn for every member, not only admins.
A member's holds Leave alone, an admin's Rename and Leave, and the owner's Rename, Leave and
Delete, in that order. The owner's Leave leads to a page that says to hand ownership over or delete
first, and a POST from the owner answers with that page and changes nothing. Invite stays an admin's
button.

**Why:** the plan puts every action on the organisation, leaving included, in the menu, and a
member who is not an admin would otherwise have no link to leave by. Answering the owner's POST with
the page they were told about, at 200, keeps a refusal from reading as an error they caused.

**Revisit if:** the menu gains an entry a plain member may not see, which would need the menu's
draw to depend on the entries.

**ADR:** none - this applies the plan's ruling on where actions sit.

## D33 — A member's menu may hold Leave

The test written for renaming asserted that a plain member's menu beside the organisation's title is
empty. D32 puts Leave in every member's menu, so the test now asserts that the rename link is not in
it, which is what US2 scenario 5 needs.

**ADR:** none - a test follows D32.

## D34 — Changing a role: the owner is refused, a bad role is a message, and anyone may step down

**Decision:** The owner's row takes no role change: the request answers 403 for an owner and an
admin alike, and the row has no menu. A `role` that is neither `admin` nor `member` changes nothing
and returns to the organisation with an error message, rather than a page of its own. Posting the
role a member already has succeeds and changes nothing. An admin may make themselves a member: the
spec lets an admin change an admin's role and names no exception for the admin's own row, and
nothing is lost, since an owner or another admin can restore it. The base view that finds the member
(`MemberMixin`) does the lookup inside `check_role`, so a non-admin is refused before any member is
looked up and learns nothing about who belongs.

**Why:** US4 scenario 4 says the owner's role is not offered and the request is refused, and the
plan's guards answer 403 to a member who belongs. The view takes only a POST from a button, so a
bad value can only come from a hand-made request and needs no page to show it. The same lookup
serves removing a member, which refuses the owner the same way.

**Revisit if:** a project wants an organisation to keep at least one admin besides the owner.

**ADR:** none - this applies the plan's rule on who may do what.

## D35 — Nobody removes themselves, and the owner is refused the way the role change refuses them

**Decision:** The remove-member page and its POST answer 403 for the person's own membership and for
the owner's, whoever asks, and the row offers the link for neither. The confirmation page names the
member once, by the email address, in an element marked `data-member-email`. Removing runs in a
transaction through `remove_user`, which is what sends django-organizations' removal signal, and
returns to the organisation's page with a message.

**Why:** US4 scenario 4 and T017 say the owner cannot be removed and a person leaves instead of
removing themselves, and leaving is where an admin is told what happens to an organisation they
own. The role change allows an admin on their own row (D34) because stepping down loses nothing an
owner cannot restore, while removing oneself here would skip the leave page.

**Revisit if:** the leave page gains a choice that removing cannot offer.

**ADR:** none - this applies the plan's rule on who may do what.

## D36 — The hand-over choice is a plain choice field over the members, not a model choice field

**Decision:** `HandoverForm.member` is a `ChoiceField` whose values are the other members' user
primary keys, listed by display name and then by membership key, and its cleaned value is the
member's `OrganizationUser`. The list shows the email address in brackets beside a name that is not
the address. The new owner is made an admin first, in the same transaction as `change_owner`, so
the former owner stays an admin without being touched. The owner's leave page links to the
hand-over page in every case, and the hand-over page offers deleting when nobody else belongs.

**Why:** the members are ordered by a name the user model may not store as fields, so the order
is worked out in Python as the members list does (D28), which a model choice field's queryset
cannot do. One person of the same name as another would otherwise be indistinguishable in the list,
which is what the address in brackets is for. Linking the leave page to hand-over without asking
whether anyone else belongs keeps that page's text true for both cases and puts the empty case
in one place.

**Revisit if:** an organisation grows large enough that the whole member list should be searched on
the server rather than drawn as options.

**ADR:** none - this applies the plan's ruling that hand-over is a searchable select.

## D37 — `mvp_forms` is a transitive dependency, declared like `flex_menu`

**Decision:** The hand-over form imports `TomSelect` from `mvp_forms.widgets`, and the dependency
check's list of accepted transitive imports (`DEP003` in `pyproject.toml`) gains `mvp_forms`
beside `flex_menu`. No dependency is added.

**Why:** django-mvp requires django-mvp-forms and draws every form on it, so the range of django-mvp
this package already pins decides which version of the widget arrives, the same reason `flex_menu`
is accepted. A second pin on a package nothing else here names would have to move with django-mvp's.

**Revisit if:** the package imports more of `mvp_forms` than the widgets, or django-mvp stops
requiring it.

**ADR:** none - this follows the existing handling of `flex_menu`.

## D38 — The switch view answers a bad choice with a message and a redirect, and the bar's panel reuses the menu rows

**Decision:** `SwitchOrganizationView` redirects every POST. A choice that is missing, not a
primary key, not one of the person's active organisations, or not theirs at all changes nothing and
adds an error message saying they do not belong to that organisation, and the person is sent to the
same place a good choice goes. The view never answers 404 or 403, so a person cannot tell a
stranger's organisation from one that does not exist. The tag `organization_switcher` in
`mvp_accounts_organizations` gives a component `current`, `organizations` and `may_create`, and
draws nothing at all, without raising, when there is no request, no current organisation or no
django-organizations. The navigation bar component's panel is a menu holding the account menu's rows
component, and each placement takes a form id of its own, because the rows submit a form outside the
menu and one page holds both placements.

**Why:** the switcher is in every page's shell, so a stale page (an organisation deleted since it
was drawn) should land on a page with a message rather than an error. One set of rows means the
two placements cannot drift apart. A submit button outside its form keeps a form out of the list's
markup, which a menu cannot hold.

**Revisit if:** a project needs the switch to answer a fetch request with JSON.

**ADR:** none - this applies the plan's ruling on the switcher and FR-014.

## D39 — The demo's wrapper draws only when there is something to switch, and the footer override is the package's own with one slot filled

**Decision:** the demo's `demo.organization_switcher` component asks the `organization_switcher` tag
for the current organisation and draws its `hidden sm:block` wrapper only when there is one, so a
person in none, and a visitor, get no empty box. The demo's sidebar footer override is django-mvp's
footer with the switcher's rows in the account menu's default slot and nothing else changed.

**Why:** a wrapper that always drew would leave an empty element in the navigation bar for a person
in no organisation, which FR-014's "nothing about a current organisation is shown" does not allow in
spirit. Copying the footer as it stands keeps the demo's account menu the same as any project's,
with the rows added, which is what the README tells a project to do.

**Revisit if:** django-mvp gives the navigation bar a way to pass attributes to the components it
lists, or the sidebar footer a slot for extra rows.

**ADR:** none - this is how the demo places the components D11 leaves to the project.

## D40 — The public surface names the two switcher components

`tests/test_app.py` lists the components the package ships. The organisation switcher adds the bar
component and the account menu rows, so the list names them.

**ADR:** none - a test follows the components FR-014 adds.

## D41 — The bar switcher's button is as wide as the stylesheet allows

The button took a width class the packaged stylesheet does not emit, so it did nothing. It takes
`max-w-xs`, which the stylesheet emits, so a long organisation name is cut short with an ellipsis
instead of widening the navigation bar.

**ADR:** none - a class the stylesheet emits.

## D42 — A member who leaves or is removed withdraws the invitations they sent

django-organizations has no way to withdraw an invitation (D8), so an admin who was removed could rejoin
through an invitation they sent earlier by adding the invited address to their own account and accepting.
Leaving and removing delete the person's pending invitations in that organisation. An invitee whose link
was withdrawn sees it can no longer be used, and is invited again by someone who remains.

**ADR:** none - a rule on two pages, recorded in the README.

## D43 — An organisation with no members left cannot be joined

An account deletion can leave an organisation with no members and no owner (D22). Accepting an invitation
to it would make the person its owner, so its invitations are unusable instead.

**ADR:** none - it applies D22.
