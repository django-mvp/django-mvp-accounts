"""The organisation pages.

Only a project that routes ``mvp_accounts.organizations.urls`` ever imports this
module, which is why it may import django-organizations where little else in the
package may.
"""

from django.apps import apps
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import (
    Case,
    Count,
    Exists,
    OuterRef,
    QuerySet,
    Subquery,
    Value,
    When,
)
from django.forms import ModelForm
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, resolve_url
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.http import url_has_allowed_host_and_scheme, urlencode
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.generic import DeleteView, FormView, TemplateView, UpdateView, View
from mvp.views import MVPTemplateView
from mvp.views.base import PageMixin
from organizations.models import (
    Organization,
    OrganizationInvitation,
    OrganizationOwner,
    OrganizationUser,
)

from mvp_accounts.organizations.access import may_create_organizations
from mvp_accounts.organizations.backends import InvitationBackend
from mvp_accounts.organizations.current import CurrentOrganization
from mvp_accounts.organizations.forms import (
    HandoverForm,
    InviteForm,
    OrganizationForm,
    RoleForm,
    SwitchForm,
)
from mvp_accounts.utils import get_display_name


@method_decorator(never_cache, name="dispatch")
class OrganizationsView(LoginRequiredMixin, MVPTemplateView):
    """List the organisations the signed-in person belongs to."""

    template_name = "mvp_accounts/organizations/list.html"
    page_title = _("Organisations")
    page_lead = _("The groups you belong to, and the part you play in each.")

    def get_breadcrumbs(self) -> list[dict]:
        """Lead back to the Account Center."""
        return [
            {"text": _("Account Center"), "href": reverse("account-center")},
            {"text": _("Organisations")},
        ]

    def get_organizations(self) -> QuerySet:
        """Return the person's active organisations, by name, with their role in each.

        Each organisation carries ``member_count`` and ``role``, which is
        ``owner``, ``admin`` or ``member``, so the page needs one query however
        many organisations the person belongs to.

        Returns:
            The organisations the signed-in person belongs to that are active.
        """
        user = self.request.user
        members = OrganizationUser.objects.filter(organization=OuterRef("pk"))
        queryset: QuerySet = (
            Organization.active.get_for_user(user)
            .annotate(
                member_count=Subquery(
                    members.order_by()
                    .values("organization")
                    .annotate(total=Count("pk"))
                    .values("total")
                ),
                is_owner=Exists(
                    OrganizationOwner.objects.filter(
                        organization=OuterRef("pk"), organization_user__user=user
                    )
                ),
                is_admin=Exists(members.filter(user=user, is_admin=True)),
            )
            .annotate(
                role=Case(
                    When(is_owner=True, then=Value("owner")),
                    When(is_admin=True, then=Value("admin")),
                    default=Value("member"),
                )
            )
            .order_by("name", "pk")
        )
        return queryset

    def get_context_data(self, **kwargs):
        """Add the person's organisations, and whether they may create one."""
        return super().get_context_data(
            organizations=self.get_organizations(),
            may_create=may_create_organizations(self.request.user),
            **kwargs,
        )


class CreateOrganizationView(UserPassesTestMixin, PageMixin, FormView):
    """Ask for a name, then create the organisation with the person as its owner."""

    template_name = "mvp_accounts/organizations/create.html"
    form_class = OrganizationForm
    page_title = _("Create an organisation")

    request: HttpRequest

    def test_func(self) -> bool:
        """Say whether the host project lets the person create organisations."""
        return may_create_organizations(self.request.user)

    def get_breadcrumbs(self) -> list[dict]:
        """Lead back to the organisations page."""
        return [
            {"text": _("Account Center"), "href": reverse("account-center")},
            {"text": _("Organisations"), "href": reverse("account_organizations")},
            {"text": _("Create")},
        ]

    def get_success_url(self) -> str:
        """Return to the organisations page."""
        return reverse("account_organizations")

    def form_valid(self, form: OrganizationForm) -> HttpResponse:
        """Create the organisation, tell the person, and move on."""
        form.create(self.request.user)
        messages.success(self.request, _("The organisation was created."))
        return super().form_valid(form)


class OrganizationMixin(LoginRequiredMixin):
    """Look the organisation up among the person's own, and guard it by role.

    The organisation is found among the signed-in person's active organisations
    only, so a person who does not belong, a superuser included, is told it is not
    found and learns nothing about it. A member who lacks the role a page asks
    for is refused, since they already know it exists.

    Attributes:
        required_role: ``member``, ``admin`` or ``owner``: who may use the page.
        organization: The organisation the address names, set before the page
            answers.
    """

    MEMBER = "member"
    ADMIN = "admin"
    OWNER = "owner"

    required_role = MEMBER
    request: HttpRequest
    kwargs: dict

    def dispatch(self, request, *args, **kwargs):
        """Find the organisation and check the role before the page answers.

        A visitor who is not signed in is sent to sign in first, by the
        ``LoginRequiredMixin``.

        Args:
            request: The request.
            *args: The view's positional arguments.
            **kwargs: The address's arguments, with the organisation's ``pk``.

        Returns:
            The page's response.

        Raises:
            Http404: The person does not belong to the organisation, or it is
                not active.
            PermissionDenied: The person belongs, and lacks the page's role.
        """
        if request.user.is_authenticated:
            self.organization = self.get_organization()
            self.check_role()
        return super().dispatch(request, *args, **kwargs)

    def get_organization(self) -> Organization:
        """Return the organisation the address names, if the person belongs to it.

        Returns:
            The active organisation with the address's primary key.

        Raises:
            Http404: The person does not belong to it, or it is not active.
        """
        return get_object_or_404(
            Organization.active.get_for_user(self.request.user), pk=self.kwargs["pk"]
        )

    def get_organization_url(self) -> str:
        """Return the address of the organisation's page."""
        return reverse("account_organization", args=[self.organization.pk])

    def is_admin(self) -> bool:
        """Say whether the person is an admin of the organisation."""
        return bool(self.organization.is_admin(self.request.user))

    def is_owner(self) -> bool:
        """Say whether the person is the organisation's owner.

        An organisation whose owner's account was deleted has no owner record,
        and is read as having nobody as its owner.

        Returns:
            True when the organisation's owner record is the person's.
        """
        return bool(
            OrganizationOwner.objects.filter(
                organization=self.organization,
                organization_user__user=self.request.user,
            ).exists()
        )

    def remove_member(self, user) -> None:
        """Take a person out of the organisation and withdraw what they invited.

        django-organizations has no way to withdraw an invitation, and one left
        behind would let a person who was removed join again by accepting it.

        Args:
            user: The member who leaves or is removed.
        """
        with transaction.atomic():
            self.organization.remove_user(user)
            self.organization.organization_invites.filter(
                invited_by=user, invitee__isnull=True
            ).delete()

    def check_role(self) -> None:
        """Refuse a person who lacks the page's role.

        Raises:
            PermissionDenied: The page asks for an admin or the owner, and the
                person is not.
        """
        if self.required_role == self.ADMIN and not self.is_admin():
            raise PermissionDenied
        if self.required_role == self.OWNER and not self.is_owner():
            raise PermissionDenied

    def get_context_data(self, **kwargs):
        """Add the organisation."""
        return super().get_context_data(organization=self.organization, **kwargs)


@method_decorator(never_cache, name="dispatch")
class OrganizationView(OrganizationMixin, MVPTemplateView):
    """Show an organisation's members, and its pending invitations to its admins."""

    template_name = "mvp_accounts/organizations/detail.html"

    def get_page_title(self) -> str:
        """Title the page with the organisation's name."""
        return str(self.organization.name)

    def get_breadcrumbs(self) -> list[dict]:
        """Lead back to the organisations page."""
        return [
            {"text": _("Account Center"), "href": reverse("account-center")},
            {"text": _("Organisations"), "href": reverse("account_organizations")},
            {"text": self.organization.name},
        ]

    def get_members(self) -> list[OrganizationUser]:
        """Return the organisation's members: owner, admins, then members.

        Each is ordered by name within its role. Each carries ``role``,
        ``display_name`` and ``is_you``. The order is worked out here, not by
        the database, because a project's user model need not have name fields.

        Returns:
            The memberships, read in one query.
        """
        members = list(
            OrganizationUser.objects.filter(organization=self.organization)
            .select_related("user")
            .annotate(
                is_owner=Exists(
                    OrganizationOwner.objects.filter(organization_user=OuterRef("pk"))
                )
            )
        )
        for member in members:
            member.role = (
                "owner" if member.is_owner else "admin" if member.is_admin else "member"
            )
            member.display_name = get_display_name(member.user)
            member.is_you = member.user_id == self.request.user.pk
        rank = {"owner": 0, "admin": 1, "member": 2}
        return sorted(
            members, key=lambda m: (rank[m.role], m.display_name.casefold(), m.pk)
        )

    def get_invitations(self) -> QuerySet:
        """Return the invitations nobody has accepted yet, by address.

        Returns:
            The organisation's pending invitations, with who sent each.
        """
        invitations: QuerySet = (
            self.organization.organization_invites.filter(invitee__isnull=True)
            .select_related("invited_by")
            .order_by("invitee_identifier", "pk")
        )
        return invitations

    def get_context_data(self, **kwargs):
        """Add the members, and what the person may do: invitations for an admin."""
        members = self.get_members()
        is_admin = any(m.is_you and m.is_admin for m in members)
        is_owner = any(m.is_you and m.is_owner for m in members)
        invitations = list(self.get_invitations()) if is_admin else []
        for invitation in invitations:
            invitation.inviter_name = get_display_name(invitation.invited_by)
        return super().get_context_data(
            members=members,
            is_admin=is_admin,
            is_owner=is_owner,
            invitations=invitations,
            **kwargs,
        )


class InviteView(OrganizationMixin, PageMixin, FormView):
    """Ask for an address, then invite it to the organisation."""

    template_name = "mvp_accounts/organizations/invite.html"
    form_class = InviteForm
    page_title = _("Invite someone")
    required_role = OrganizationMixin.ADMIN

    def get_breadcrumbs(self) -> list[dict]:
        """Lead back to the organisation's page."""
        return [
            {"text": _("Account Center"), "href": reverse("account-center")},
            {"text": _("Organisations"), "href": reverse("account_organizations")},
            {"text": self.organization.name, "href": self.get_success_url()},
            {"text": _("Invite")},
        ]

    def get_form_kwargs(self) -> dict:
        """Give the form the organisation."""
        return {**super().get_form_kwargs(), "organization": self.organization}

    def get_success_url(self) -> str:
        """Return to the organisation's page."""
        return self.get_organization_url()

    def form_valid(self, form: InviteForm) -> HttpResponse:
        """Invite the address, tell the person, and move on."""
        InvitationBackend().invite(
            self.request,
            self.organization,
            form.cleaned_data["address"],
            self.request.user,
        )
        messages.success(self.request, _("The invitation was sent."))
        return super().form_valid(form)


@method_decorator(never_cache, name="dispatch")
class InvitationView(MVPTemplateView):
    """Show an invitation link to whoever opens it, and accept it when they may.

    What the page shows is decided by ``InvitationBackend.get_state``. Only the
    invited person's own states name the organisation, who invited and the
    address, so a link that was forwarded or has gone stale tells a stranger
    nothing. An invitation that cannot be used answers 410.

    Attributes:
        invitation: The invitation the link names, or ``None``.
        state: The state the page is in, one of the backend's state names.
    """

    template_name = "mvp_accounts/organizations/invitation.html"
    http_method_names = ["get", "post", "head", "options"]

    invitation: OrganizationInvitation | None
    state: str
    titles = {
        InvitationBackend.SIGNED_OUT: _("You have an invitation"),
        InvitationBackend.UNCONFIRMED: _("Confirm your email address"),
        InvitationBackend.OTHER_ADDRESS: _("This invitation is for another address"),
        InvitationBackend.MEMBER: _("You already belong to this organisation"),
        InvitationBackend.UNUSABLE: _("This invitation can no longer be used"),
    }

    def dispatch(self, request, *args, **kwargs):
        """Read the invitation and decide its state before the page answers.

        Args:
            request: The request.
            *args: The view's positional arguments.
            **kwargs: The address's arguments, with the invitation's ``guid``.

        Returns:
            The page's response.
        """
        self.backend = InvitationBackend()
        self.invitation = self.backend.get_invitation(kwargs["guid"])
        self.state = self.backend.get_state(self.invitation, request.user)
        return super().dispatch(request, *args, **kwargs)

    def get_page_title(self) -> str:
        """Title the page for its state, the open one with the organisation."""
        if self.state == InvitationBackend.OPEN and self.invitation is not None:
            return _("Join %(organization)s") % {
                "organization": self.invitation.organization.name
            }
        return str(self.titles[self.state])

    def get_breadcrumbs(self) -> list[dict]:
        """Lead back to the Account Center."""
        return [
            {"text": _("Account Center"), "href": reverse("account-center")},
            {"text": _("Organisations"), "href": reverse("account_organizations")},
            {"text": _("Invitation")},
        ]

    def get_context_data(self, **kwargs):
        """Add the state, and only the details that state may show."""
        context = {"state": self.state}
        if self.state == InvitationBackend.SIGNED_OUT:
            context.update(self.get_entrance_links())
        invitation = self.invitation
        if invitation is not None:
            if self.state in (InvitationBackend.OPEN, InvitationBackend.MEMBER):
                context["organization"] = invitation.organization
            if self.state == InvitationBackend.OPEN:
                context["inviter_name"] = get_display_name(invitation.invited_by)
            if self.state == InvitationBackend.UNCONFIRMED:
                context["address"] = invitation.invitee_identifier
        return super().get_context_data(**context, **kwargs)

    def get_entrance_links(self) -> dict:
        """Return where a visitor signs up and signs in, each coming back here.

        With allauth the visitor is sent to its sign-up page, unless sign-up is
        closed, and its sign-in page. Without it they are sent to the project's
        ``LOGIN_URL``, and there is no sign-up to offer.

        Returns:
            ``signup_url``, which is ``None`` when sign-up is not offered, and
            ``login_url``, each with ``next`` set to this page.
        """
        query = urlencode({REDIRECT_FIELD_NAME: self.request.path})
        if not apps.is_installed("allauth.account"):
            return {
                "signup_url": None,
                "login_url": f"{resolve_url(settings.LOGIN_URL)}?{query}",
            }
        from allauth.account.adapter import get_adapter

        is_open = get_adapter(self.request).is_open_for_signup(self.request)
        return {
            "signup_url": f"{reverse('account_signup')}?{query}" if is_open else None,
            "login_url": f"{reverse('account_login')}?{query}",
        }

    def render_to_response(self, context, **response_kwargs):
        """Answer 410 for an invitation nobody can use."""
        if self.state == InvitationBackend.UNUSABLE:
            response_kwargs["status"] = 410
        return super().render_to_response(context, **response_kwargs)

    def post(self, request, *args, **kwargs) -> HttpResponse:
        """Accept the invitation, or send the invited address's confirmation email.

        Only the person whose account holds the address, confirmed, becomes a
        member. Anyone else, and anyone who opens a link that cannot be used, is
        shown the page for their state and changes nothing.

        Args:
            request: The request.
            *args: The view's positional arguments.
            **kwargs: The address's arguments, with the invitation's ``guid``.

        Returns:
            A redirect to the organisation after joining, or to this page after
            the confirmation email was sent, otherwise the page.
        """
        if "confirm_address" in request.POST:
            if self.state == InvitationBackend.UNCONFIRMED and self.invitation:
                return self.confirm_address(self.invitation)
        else:
            self.state = self.backend.accept(kwargs["guid"], request.user)
            if self.state == InvitationBackend.JOINED and self.invitation is not None:
                messages.success(request, _("You joined the organisation."))
                return HttpResponseRedirect(
                    reverse(
                        "account_organization", args=[self.invitation.organization_id]
                    )
                )
        response: HttpResponse = self.render_to_response(
            self.get_context_data(**kwargs)
        )
        return response

    def confirm_address(self, invitation: OrganizationInvitation) -> HttpResponse:
        """Send allauth's confirmation email for the invited address.

        Args:
            invitation: The invitation, sent to an address the person has not
                confirmed.

        Returns:
            A redirect back to this page.
        """
        from allauth.account.internal.flows.email_verification import (
            send_verification_email_to_address,
        )
        from allauth.account.models import EmailAddress

        address = EmailAddress.objects.get_for_user(
            self.request.user, invitation.invitee_identifier
        )
        if send_verification_email_to_address(self.request, address):
            messages.success(self.request, _("A confirmation email was sent."))
        else:
            messages.warning(
                self.request, _("A confirmation email was sent a moment ago.")
            )
        return HttpResponseRedirect(self.request.path)


@method_decorator(never_cache, name="dispatch")
class SwitchOrganizationView(LoginRequiredMixin, View):
    """Choose the organisation the person works in, and return them to the page."""

    http_method_names = ["post", "options"]

    def post(self, request, *args, **kwargs) -> HttpResponse:
        """Switch to the chosen organisation when the person belongs to it.

        Args:
            request: The request, with the chosen ``organization`` and the
                address to return to as ``next``.
            *args: The view's positional arguments.
            **kwargs: The address's arguments.

        Returns:
            A redirect to ``next`` when it is an address on this site, otherwise
            to the organisations page. A choice that is missing, malformed, not
            one of the person's active organisations, changes nothing and
            leaves an error message.
        """
        form = SwitchForm(request.POST)
        organization = None
        if form.is_valid():
            organization = (
                Organization.active.get_for_user(request.user)
                .filter(pk=form.cleaned_data["organization"])
                .first()
            )
        if organization is None:
            messages.error(request, _("You do not belong to that organisation."))
        else:
            CurrentOrganization().set(request, organization)
        return HttpResponseRedirect(self.get_success_url(form))

    def get_success_url(self, form: SwitchForm) -> str:
        """Return where to send the person: ``next`` if it is on this site.

        Args:
            form: The submitted form, valid or not.

        Returns:
            The address ``next`` names when it is safe, otherwise the
            organisations page.
        """
        target: str = form.data.get("next", "")
        if target and url_has_allowed_host_and_scheme(
            target,
            allowed_hosts={self.request.get_host()},
            require_https=self.request.is_secure(),
        ):
            return target
        return reverse("account_organizations")


class RemindView(OrganizationMixin, View):
    """Send a pending invitation's email again."""

    http_method_names = ["post", "options"]
    required_role = OrganizationMixin.ADMIN

    def post(self, request, *args, **kwargs) -> HttpResponse:
        """Send the email again, tell the person, and return to the organisation.

        Args:
            request: The request.
            *args: The view's positional arguments.
            **kwargs: The address's arguments.

        Returns:
            A redirect to the organisation's page.

        Raises:
            Http404: The invitation is not one of this organisation's pending
                invitations.
        """
        invitation = get_object_or_404(
            self.organization.organization_invites.filter(invitee__isnull=True),
            pk=self.kwargs["invitation_pk"],
        )
        InvitationBackend().remind(request, invitation)
        messages.success(request, _("The invitation was sent again."))
        return HttpResponseRedirect(self.get_organization_url())


class RenameOrganizationView(OrganizationMixin, PageMixin, UpdateView):
    """Ask for a new name, then rename the organisation."""

    template_name = "mvp_accounts/organizations/rename.html"
    form_class = OrganizationForm
    page_title = _("Rename the organisation")
    required_role = OrganizationMixin.ADMIN

    def get_object(self, queryset=None) -> Organization:
        """Return a fresh copy of the organisation for the form to change.

        The form writes a submitted name onto the object it is given, even one it
        then refuses, and the page must keep showing the name the organisation
        still has.

        Args:
            queryset: Not used.

        Returns:
            The organisation, read again.
        """
        return Organization.objects.get(pk=self.organization.pk)

    def get_breadcrumbs(self) -> list[dict]:
        """Lead back to the organisation's page."""
        return [
            {"text": _("Account Center"), "href": reverse("account-center")},
            {"text": _("Organisations"), "href": reverse("account_organizations")},
            {"text": self.organization.name, "href": self.get_success_url()},
            {"text": _("Rename")},
        ]

    def get_success_url(self) -> str:
        """Return to the organisation's page."""
        return self.get_organization_url()

    def form_valid(self, form: ModelForm) -> HttpResponse:
        """Rename the organisation and tell the person."""
        messages.success(self.request, _("The organisation was renamed."))
        return super().form_valid(form)


class DeleteOrganizationView(OrganizationMixin, PageMixin, DeleteView):
    """Ask the owner to confirm, then delete the organisation."""

    template_name = "mvp_accounts/organizations/delete.html"
    page_title = _("Delete this organisation?")
    required_role = OrganizationMixin.OWNER

    def get_object(self, queryset=None) -> Organization:
        """Return the organisation the address names."""
        return self.organization

    def get_breadcrumbs(self) -> list[dict]:
        """Lead back to the organisation's page."""
        return [
            {"text": _("Account Center"), "href": reverse("account-center")},
            {"text": _("Organisations"), "href": reverse("account_organizations")},
            {"text": self.organization.name, "href": self.get_organization_url()},
            {"text": _("Delete")},
        ]

    def get_success_url(self) -> str:
        """Return to the organisations page."""
        return reverse("account_organizations")

    def form_valid(self, form) -> HttpResponse:
        """Delete the organisation, with its memberships and invitations."""
        response = super().form_valid(form)
        messages.success(self.request, _("The organisation was deleted."))
        return response


class LeaveOrganizationView(OrganizationMixin, PageMixin, TemplateView):
    """Ask a member to confirm leaving, and remove them when they do.

    The owner cannot leave: their page says to hand ownership over or delete the
    organisation first, and a POST from them changes nothing.
    """

    template_name = "mvp_accounts/organizations/leave.html"
    owner_template_name = "mvp_accounts/organizations/leave_owner.html"
    page_title = _("Leave this organisation?")

    def get_template_names(self) -> list[str]:
        """Use the owner's page for the owner."""
        if self.is_owner():
            return [self.owner_template_name]
        return [self.template_name]

    def get_page_title(self) -> str:
        """Tell the owner, in the title, that they own it."""
        if self.is_owner():
            return str(_("You own this organisation"))
        return str(self.page_title)

    def get_breadcrumbs(self) -> list[dict]:
        """Lead back to the organisation's page."""
        return [
            {"text": _("Account Center"), "href": reverse("account-center")},
            {"text": _("Organisations"), "href": reverse("account_organizations")},
            {"text": self.organization.name, "href": self.get_organization_url()},
            {"text": _("Leave")},
        ]

    def post(self, request, *args, **kwargs) -> HttpResponse:
        """Remove the person from the organisation, unless they own it.

        Args:
            request: The request.
            *args: The view's positional arguments.
            **kwargs: The address's arguments.

        Returns:
            A redirect to the organisations page once they have left, and the
            owner's page, with nothing changed, for the owner.
        """
        if self.is_owner():
            response: HttpResponse = self.get(request, *args, **kwargs)
            return response
        self.remove_member(request.user)
        messages.success(request, _("You left the organisation."))
        return HttpResponseRedirect(reverse("account_organizations"))


class MemberMixin(OrganizationMixin):
    """Look a member up among the organisation's own memberships, for an admin.

    The member is named by the address's ``user_pk`` and found only among this
    organisation's memberships, so a person of another organisation is not
    found and nothing of theirs can change. The owner is refused: they neither
    change role nor leave by the admin's hand.

    Attributes:
        required_role: Admin, for every page that manages the members.
        membership: The membership the address names, set before the page
            answers.
    """

    required_role = OrganizationMixin.ADMIN
    membership: OrganizationUser

    def check_role(self) -> None:
        """Check the person is an admin, then find the member they act on.

        Raises:
            PermissionDenied: The person is not an admin, or the member is the
                owner.
            Http404: The named member is not one of the organisation's members.
        """
        super().check_role()
        self.membership = get_object_or_404(
            OrganizationUser.objects.select_related("user"),
            organization=self.organization,
            user_id=self.kwargs["user_pk"],
        )
        if OrganizationOwner.objects.filter(organization_user=self.membership).exists():
            raise PermissionDenied


class ChangeMemberRoleView(MemberMixin, View):
    """Make a member an admin, or an admin a member, at once."""

    http_method_names = ["post", "options"]

    def post(self, request, *args, **kwargs) -> HttpResponse:
        """Apply the chosen role and return to the organisation.

        Args:
            request: The request, with the chosen ``role``.
            *args: The view's positional arguments.
            **kwargs: The address's arguments.

        Returns:
            A redirect to the organisation's page, with a message for the
            outcome. A role that is neither ``admin`` nor ``member`` changes
            nothing.
        """
        form = RoleForm(request.POST)
        if form.is_valid():
            is_admin = form.cleaned_data["role"] == RoleForm.ADMIN
            if self.membership.is_admin != is_admin:
                self.membership.is_admin = is_admin
                self.membership.save(update_fields=["is_admin"])
            messages.success(request, _("The role was changed."))
        else:
            messages.error(request, _("Choose admin or member."))
        return HttpResponseRedirect(self.get_organization_url())


class RemoveMemberView(MemberMixin, PageMixin, TemplateView):
    """Ask an admin to confirm removing a member, and remove them when they do.

    Nobody removes themselves here: they leave instead, which tells them what
    becomes of an organisation they own.
    """

    template_name = "mvp_accounts/organizations/remove_member.html"
    page_title = _("Remove this member?")

    def check_role(self) -> None:
        """Refuse the person's own membership, as well as the owner's.

        Raises:
            PermissionDenied: The member is the person themselves, or the owner,
                or the person is not an admin.
            Http404: The named member is not one of the organisation's members.
        """
        super().check_role()
        if self.membership.user_id == self.request.user.pk:
            raise PermissionDenied

    def get_breadcrumbs(self) -> list[dict]:
        """Lead back to the organisation's page."""
        return [
            {"text": _("Account Center"), "href": reverse("account-center")},
            {"text": _("Organisations"), "href": reverse("account_organizations")},
            {"text": self.organization.name, "href": self.get_organization_url()},
            {"text": _("Remove member")},
        ]

    def get_context_data(self, **kwargs):
        """Add the member, so the page names them by their email."""
        return super().get_context_data(member=self.membership.user, **kwargs)

    def post(self, request, *args, **kwargs) -> HttpResponse:
        """Remove the member from the organisation.

        Args:
            request: The request.
            *args: The view's positional arguments.
            **kwargs: The address's arguments.

        Returns:
            A redirect to the organisation's page.
        """
        self.remove_member(self.membership.user)
        messages.success(request, _("The member was removed."))
        return HttpResponseRedirect(self.get_organization_url())


class HandoverView(OrganizationMixin, PageMixin, FormView):
    """Ask the owner which other member is to own the organisation, and hand it over.

    The former owner stays an admin. An organisation with no other member is
    shown without the form, and offers deleting instead.
    """

    template_name = "mvp_accounts/organizations/handover.html"
    form_class = HandoverForm
    page_title = _("Hand over ownership")
    required_role = OrganizationMixin.OWNER

    def get_breadcrumbs(self) -> list[dict]:
        """Lead back to the organisation's page."""
        return [
            {"text": _("Account Center"), "href": reverse("account-center")},
            {"text": _("Organisations"), "href": reverse("account_organizations")},
            {"text": self.organization.name, "href": self.get_success_url()},
            {"text": _("Hand over")},
        ]

    def get_form_kwargs(self) -> dict:
        """Give the form the organisation."""
        return {**super().get_form_kwargs(), "organization": self.organization}

    def get_success_url(self) -> str:
        """Return to the organisation's page."""
        return self.get_organization_url()

    def form_valid(self, form: HandoverForm) -> HttpResponse:
        """Make the chosen member an admin and the owner, and tell the person."""
        new_owner = form.cleaned_data["member"]
        with transaction.atomic():
            if not new_owner.is_admin:
                new_owner.is_admin = True
                new_owner.save(update_fields=["is_admin"])
            self.organization.change_owner(new_owner)
        messages.success(self.request, _("Ownership was handed over."))
        return super().form_valid(form)
