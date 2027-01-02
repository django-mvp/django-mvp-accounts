# Organisations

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

## Read the organisation a person is working in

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

## Who may create organisations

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

## Create an organisation

A person who may create organisations opens the Organisations page and chooses Create.
`CreateOrganizationView`, routed as `account_organization_create`, asks for a name, up to the
length django-organizations allows and with no control or text-direction characters, and makes the person the
owner and an admin. Names need not be unique. A person the setting below refuses gets a 403 on
the page and on the form, and is not shown the button. `OrganizationForm` is the form, and its
`create(user)` does the work.

## Open an organisation

`OrganizationView`, routed as `account_organization`, shows the members, the owner first, then the
admins, then the members, each by name, with the row of the person looking marked. Owners and
admins also see the pending invitations. Only a member can open it. A person who does not belong,
a superuser included, and an organisation that is not active, get a 404, so nothing tells them the
organisation exists. A member who lacks the role a page needs gets a 403.

To build a page of your own on the same rules, subclass `OrganizationMixin` in
`mvp_accounts.organizations.views`. It finds the organisation from `pk` among the person's own,
and `required_role` is `OrganizationMixin.MEMBER`, `ADMIN` or `OWNER`.

## Invite someone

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

## Remind an invitee

Each pending invitation has a Remind button for owners and admins. `RemindView`, routed as
`account_organization_remind`, takes a POST only and sends the same email again, leaving the
invitation as it was. An invitation that is accepted, or belongs to another organisation, is a 404.
`InvitationBackend.remind(request, invitation)` sends it.

## Join an organisation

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

## Leave an organisation

Every member has Leave in the "more" menu beside the organisation's title. `LeaveOrganizationView`,
routed as `account_organization_leave`, asks them to confirm, and confirming removes their
membership and withdrawing the invitations they sent that nobody has accepted, so the organisation
is gone from their list and, if it was the one they were working in,
`get_current_organization` returns their next one. The owner cannot leave: their page says to
hand ownership to another member or delete the organisation first, with a link to each, and a
POST from them changes nothing. Someone who does not belong gets a 404.

## Rename or delete an organisation

An owner or an admin chooses Rename from the "more" menu beside the title. `RenameOrganizationView`,
routed as `account_organization_rename`, asks for the name with the same form as creating, and every
member sees the new one. Only the owner is offered Delete, last in the same menu.
`DeleteOrganizationView`, routed as `account_organization_delete`, asks them to confirm on its own
page, and deleting removes the organisation, its members' membership and its pending invitations. An
admin gets a 403 on both the page and the POST.

Where a person is named on a page or in the email, `get_display_name(user)` in `mvp_accounts.utils`
gives their full name, or their email address when they have none.

## Change a member's role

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

## Remove a member

An owner or an admin chooses Remove in a member's row menu. `RemoveMemberView`, routed as
`account_organization_member_remove`, asks them to confirm on its own page, which names the member by
their email address, and confirming removes their membership and withdraws the invitations they
sent that nobody has accepted. The owner cannot be removed and
neither can the person themselves, who leaves instead: each is a 403, and neither row offers the
link. A `user_pk` of someone who is not a member of this organisation is a 404. A person who was
removed can be invited again.

## Hand over ownership

The owner chooses Hand over ownership in the "more" menu, between Rename and Leave, or on their own
leave page. `HandoverView`, routed as `account_organization_handover`, shows a searchable select
of the other members, by name, from `HandoverForm`, whose `media` the page renders. Choosing one and
confirming makes that member the owner and an admin, in one transaction, and the former owner stays
on as an admin. A value that is not another member of this organisation is refused on the field and
nothing changes. An organisation with nobody else in it shows the page without the form and offers
deleting. An admin or a member gets a 403 on the page and the POST, and is offered no link to it.

## Switch organisation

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

## Place the switcher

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
