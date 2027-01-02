# ADR 0009 — Organisations: leaving, handing over, the current organisation and joining after sign-up

**Status:** accepted

## Decision

django-organizations has no page or method for four things a person expects of organisations in
an account area. This package builds them on top of django-organizations' own models, and adds no
model and no migration for any of them.

- **Leaving.** A member ends their own membership from a page of their own. The owner cannot
  leave: the page tells them to hand ownership over or delete the organisation first.
- **Handing over ownership.** The owner chooses another member on a page and becomes an admin.
  django-organizations has the method that changes the owner, `change_owner()`, and no page for
  it. Without one the owner could never leave.
- **The current organisation and switching.** The organisation a person is working in is kept in
  the browser session, not on the account. A person who has chosen none works in their first
  organisation by name. A view of the host project reads it with
  `get_current_organization(request)`, and a POST route switches it.
- **Joining after sign-up.** An invitation sent to a person without an account leads them to the
  site's own sign-up or sign-in and back to the invitation. django-organizations' own route for
  this shows a registration form of its own, which would bypass the site's sign-up, its address
  verification and its social sign-in.

Each is built here, in `mvp_accounts/organizations/`, and none is written into
django-organizations' tables beyond the rows it already keeps.

## Why

- Leaving and handing over ownership are part of managing the organisations you belong to, and
  a person cannot do either from the Account Center without them.
- The current organisation has to be kept somewhere that needs no model. The session does, at
  the price of starting again from the first organisation by name on a new sign-in.
- Joining after sign-up has to go through the site's own sign-up, or an invited person gets a
  second, differently checked way to make an account.

django-organizations' issue tracker was searched on 2027-01-01 for each of the four and holds no
issue for any of them, so there is nothing to link and nothing waiting to be built upstream.

## Revisit if

- django-organizations adds any of the four. The package's version of it goes, and the page keeps
  only what django-organizations does not do.
- A project needs the current organisation to survive sign-out. It would then be stored on the
  account, which needs a model this package does not have.
- A person needs to join by an address other than the one invited. Accepting is limited to a
  verified address the person holds, and a second route would reopen what that closes.
- django-organizations adds a way to withdraw an invitation. Leaving and removing delete the
  person's pending invitations in the organisation today, and a person removed can be invited
  again by someone who remains. Withdrawing through the package would replace the deletion.
