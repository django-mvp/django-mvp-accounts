# Research — 006 Organisations

## Assumptions checked

Run on 2026-11-09, before the specification gate.

- **django-organizations 2.7.0 runs on this package's newest Django.** Installed alongside the
  package's own environment (Django 6.1.2) with `organizations` in `INSTALLED_APPS`: its migrations
  apply, `makemigrations --check organizations` reports no changes, an organisation can be created,
  `add_user()` makes the first person owner, `change_owner()` hands ownership over, and a
  model-tracked invitation is created with its own link identifier.
- **It brings django-extensions with it.** django-extensions 4.1 is installed as its dependency,
  for the slug field.
- **Its pages and their permissions are as the specification reads them.** From the 2.7.0 source:
  listing and creating need a signed-in person, viewing an organisation and its members list need
  membership, renaming, inviting, reminding, editing and removing a member need an admin, and
  deleting needs the owner. There is no view for leaving, for handing over ownership or for a
  current organisation.
- **Its invitation flow for a new person uses its own registration form.** `ModelInvitation`
  renders `UserRegistrationForm` for a person who is not signed in, and lets any signed-in person
  other than the sender accept. Both are why D3 and D4 exist.
- **The Account Center takes another entry and card the way the API tokens pages do.** FS-005's
  entry and card, drawn only when their URLs resolve, are on main and covered by tests.

## Build research

Run on 2027-01-01, against main of that day, before planning.

### Planning notes

There is no `planning-notes.md` for this feature.

### The screens

There is no prototype. The screens the maintainer approved were drawn in a sketch whose code is no
longer on this branch, so the look is rebuilt from the rulings he gave on it, in *The look* in
`plan.md`, using the package's existing components.

### What django-organizations 2.7.0 gives, read from the installed package

- **R10 Models.** `Organization` (`name`, `slug`, `is_active`, `created`, `modified`, `users`
  through `OrganizationUser`), `OrganizationUser` (`user`, `organization`, `is_admin`),
  `OrganizationOwner` (one per organisation, pointing at an `OrganizationUser`) and
  `OrganizationInvitation` (`organization`, `invited_by`, `invitee`, `invitee_identifier`, `guid`,
  `created`). `Organization.active` lists the active ones.
- **R11 Predicates and changes.** `is_member`, `is_admin` and `is_owner` answer who may do what.
  `add_user`, `remove_user` and `change_owner(organization_user)` make the changes, and
  `OrganizationUser.delete()` refuses the owner. `utils.create_organization(user, name)` makes the
  organisation, its owner's membership and the owner record in one call.
- **R12 Its views do not fit.** They look an organisation up by primary key and raise a 403 naming
  the organisation for a non-member, so a non-member learns it exists. `OrganizationAddForm` asks
  for an owner's email address and invites that person. `OrganizationUserAddForm.save()` builds a
  membership from whatever `invite_by_email` returns, which is an invitation under the model-tracked
  backend, so it cannot be used with it. The package therefore writes its own views and forms over
  R11 and keeps the predicates.
- **R13 Model-tracked invitations.** `ModelInvitation.invite_by_email` creates the invitation with
  a lower-cased address and sends one plain-text email. `activate(user)` adds the member with
  `add_user` and records the invitee. The backend's registration form for a signed-out visitor and
  its rule that any signed-in person but the sender may accept are the two reasons for D3 and D4. The
  backend is chosen by the `INVITATION_BACKEND` setting, read once when `organizations` is first
  imported.
- **R14 Accepting twice.** A person who is already a member cannot be added again (`unique_together`
  on user and organisation), so an invitation for a member is shown as such and left pending.

### What django-mvp and the package already give

- **R15 The Account Center menu** takes an entry with `AccountCenterMenu.append(entry, ...)`. The
  package's `AccountEntry` marks the entry current on the pages under it, and an entry whose view
  name does not resolve is dropped. The API tokens entry sits in the Account group.
- **R16 The navigation bar** draws the Cotton components named in `MVP_CONFIG["layout"]["navbar"]["end"]`,
  with no attributes, so a project that wants the switcher hidden on a phone names a component of
  its own that wraps the package's.
- **R17 The account menu** (`mvp/user/sidebar_menu`) takes extra rows in its default slot.
- **R18 Branded email** is `mvp/email/base.html` with `c-mvp.email.*` components, as the package's
  allauth emails use.
- **R19 A searchable select** is `mvp_forms.widgets.TomSelect`, whose media carries its script and
  stylesheet, installed with django-mvp-forms (0.12.0 in the lock).
- **R20 The pages' shape** is the API tokens pages: `MVPTemplateView` for a page, `PageMixin` with
  `FormView` for a form, `c-mvp.page.title` with an `actions` slot, `c-card` with body and footer,
  `c-mvp.page.list.empty` for an empty list.

### Limits

- **R21 Sign-up with mandatory email verification** may end the person at allauth's own pages
  rather than at the invitation, since allauth decides where confirmation lands. The invitation
  link in the email still works once they are signed in. The README says so.

## What already exists

| New code | Where the search stopped | What it found |
|---|---|---|
| The organisations, members, roles and invitations | 6, an established package | django-organizations holds all of it. The package adds no model. |
| Who may invite, rename, delete, remove | 3, a dependency | `is_member`, `is_admin`, `is_owner` on `Organization`. |
| Creating an organisation with its owner | 3, a dependency | `organizations.utils.create_organization`. |
| Changing the owner | 3, a dependency | `Organization.change_owner`. |
| Adding and removing a member | 3, a dependency | `add_user`, `remove_user`, `OrganizationInvitation.activate`. |
| The create-access setting | 2, this repository | Same shape as `tokens/access.py`. A second small module with the same reading, because the two settings name different functions. |
| The organisation and members pages | 2, this repository | The tokens pages' structure. New templates, not reused, because the content differs. |
| The Account Center entry and card | 2, this repository | `AccountEntry` and the card blocks in `mvp/account/overview.html`. |
| Invitation and reminder emails | 3, a dependency | django-mvp's email base and components. The backend's own plain-text email is replaced. |
| Searchable select for the handover | 3, a dependency | `mvp_forms.widgets.TomSelect`. |
| Switching the current organisation | 7, new code | Nothing holds a current organisation. A session value, a resolver, a POST view and two components. |
| Leaving, handing over, joining after sign-up | 7, new code | django-organizations has none (ADR, searched 2027-01-01). |
| The invitation backend | 3, a dependency, then 7 | A small subclass of `ModelInvitation`: branded email and the package's link, and nothing else. |
