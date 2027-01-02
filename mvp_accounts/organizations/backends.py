"""Invitations to an organisation, kept in the database and sent by email.

Only a project that routes ``mvp_accounts.organizations.urls`` ever imports this
module, which is why it may import django-organizations.
"""

from django.apps import apps
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.db import IntegrityError, connection, transaction
from django.http import HttpRequest
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.translation import gettext as _
from organizations.backends.modeled import ModelInvitation
from organizations.models import Organization, OrganizationInvitation

from mvp_accounts.utils import get_display_name


class InvitationBackend(ModelInvitation):
    """Create invitations and send them on the site's branded email layout.

    The package's pages use it directly, so no setting names it. It serves no
    URLs: the invitation's link leads to the package's own page, never to
    django-organizations' registration form. Emails go out from
    ``DEFAULT_FROM_EMAIL`` with no reply address, once the write that made the
    invitation has committed.

    Attributes:
        html_template: The template of the email's HTML part.
        text_template: The template of the email's plain text part.
        SIGNED_OUT: The state of an invitation opened by a visitor.
        OPEN: The state of one the signed-in person may accept.
        UNCONFIRMED: The state of one sent to an address the person has added
            and not confirmed.
        OTHER_ADDRESS: The state of one sent to an address the person lacks.
        MEMBER: The state of one to an organisation the person already belongs to.
        UNUSABLE: The state of one nobody can accept any more.
        JOINED: What ``accept`` returns when the person became a member.
    """

    SIGNED_OUT = "signed_out"
    OPEN = "open"
    UNCONFIRMED = "unconfirmed"
    OTHER_ADDRESS = "other_address"
    MEMBER = "member"
    UNUSABLE = "unusable"
    JOINED = "joined"

    html_template = "mvp_accounts/email/organization_invitation.html"
    text_template = "mvp_accounts/email/organization_invitation.txt"

    def get_urls(self) -> list:
        """Serve no URLs."""
        return []

    def get_pending(
        self, organization: Organization, address: str
    ) -> OrganizationInvitation | None:
        """Return the invitation nobody has accepted yet for an address, if any.

        Args:
            organization: The organisation invited to.
            address: The email address, in any case.

        Returns:
            The oldest pending invitation of the organisation for the address,
            or ``None``.
        """
        invitation: OrganizationInvitation | None = (
            self.invitation_model.objects.filter(
                organization=organization,
                invitee__isnull=True,
                invitee_identifier__iexact=address,
            )
            .order_by("pk")
            .first()
        )
        return invitation

    def invite(
        self,
        request: HttpRequest,
        organization: Organization,
        address: str,
        sender,
    ) -> OrganizationInvitation:
        """Invite an address to an organisation and send it the email.

        An address that already has a pending invitation keeps it, and gets the
        email again. The email is prepared inside the transaction, so one that
        cannot be prepared leaves no invitation, and is sent once it commits,
        so a write that rolls back sends nothing.

        Args:
            request: The request, which gives the invitation's absolute link.
            organization: The organisation invited to.
            address: The email address, in any case and with stray spaces.
            sender: The person inviting.

        Returns:
            The invitation, new or reused.
        """
        address = address.strip().lower()
        with transaction.atomic():
            invitation = self.get_pending(organization, address)
            if invitation is None:
                invitation = self.invitation_model.objects.create(
                    organization=organization,
                    invited_by=sender,
                    invitee_identifier=address,
                )
            self.queue_email(request, invitation, sender)
        return invitation

    def remind(self, request: HttpRequest, invitation: OrganizationInvitation) -> None:
        """Send a pending invitation's email again, and change nothing else.

        The email names the person who invited, as the first one did, and is sent
        once the surrounding write commits.

        Args:
            request: The request, which gives the invitation's absolute link.
            invitation: The pending invitation to send again.
        """
        with transaction.atomic():
            self.queue_email(request, invitation, invitation.invited_by)

    def queue_email(
        self, request: HttpRequest, invitation: OrganizationInvitation, sender
    ) -> None:
        """Prepare the invitation email now and send it when the write commits.

        Args:
            request: The request, which gives the absolute link.
            invitation: The invitation to send.
            sender: The person the email names as inviting.
        """
        transaction.on_commit(self.build_message(request, invitation, sender).send)

    def build_message(
        self, request: HttpRequest, invitation: OrganizationInvitation, sender
    ) -> EmailMultiAlternatives:
        """Prepare the invitation email, in HTML and in plain text.

        Args:
            request: The request, which gives the absolute link.
            invitation: The invitation to send.
            sender: The person the email names as inviting.

        Returns:
            The message, not yet sent.
        """
        context = {
            "inviter_name": get_display_name(sender),
            "organization": invitation.organization,
            "url": request.build_absolute_uri(
                reverse("account_organization_invitation", args=[invitation.guid])
            ),
        }
        subject = _("%(inviter)s invited you to join %(organization)s") % {
            "inviter": context["inviter_name"],
            "organization": invitation.organization.name,
        }
        message = EmailMultiAlternatives(
            " ".join(subject.split()),
            render_to_string(self.text_template, context, request=request),
            settings.DEFAULT_FROM_EMAIL,
            [invitation.invitee_identifier],
        )
        message.attach_alternative(
            render_to_string(self.html_template, context, request=request),
            "text/html",
        )
        return message

    def get_invitation(self, guid) -> OrganizationInvitation | None:
        """Return the invitation a link names, with its organisation.

        Args:
            guid: The link's identifier.

        Returns:
            The invitation, or ``None`` when the link names nothing.
        """
        invitation: OrganizationInvitation | None = (
            self.invitation_model.objects.select_related("organization")
            .filter(guid=str(guid))
            .first()
        )
        return invitation

    def holds_address(self, user, address: str) -> bool:
        """Say whether a person's account holds an address, confirmed.

        With allauth installed the address has to be one it lists for the person
        and has confirmed. Without it the account's own email address is the one
        held.

        Args:
            user: The signed-in person.
            address: The email address, in any case.

        Returns:
            True when the person holds the address.
        """
        if apps.is_installed("allauth.account"):
            from allauth.account.utils import has_verified_email

            return bool(has_verified_email(user, address))
        return bool((user.email or "").casefold() == address.casefold())

    def holds_unconfirmed(self, user, address: str) -> bool:
        """Say whether a person has added an address and not yet confirmed it.

        Args:
            user: The signed-in person.
            address: The email address, in any case.

        Returns:
            True when allauth lists the address for the person as unconfirmed.
            Always False without allauth.
        """
        if not apps.is_installed("allauth.account"):
            return False
        from allauth.account.models import EmailAddress

        return bool(
            EmailAddress.objects.filter(
                user=user, email__iexact=address, verified=False
            ).exists()
        )

    def get_state(self, invitation: OrganizationInvitation | None, user) -> str:
        """Decide which page an invitation shows a person.

        Args:
            invitation: The invitation the link names, or ``None`` for a link
                that names nothing.
            user: The person opening it, or a visitor who is not signed in.

        Returns:
            ``UNUSABLE`` when it is accepted, its organisation is not active or has
            no members left, or it does not exist, otherwise ``SIGNED_OUT``, ``MEMBER``, ``OPEN``,
            ``UNCONFIRMED`` or ``OTHER_ADDRESS``.
        """
        if (
            invitation is None
            or invitation.invitee_id is not None
            or not invitation.organization.is_active
            or not invitation.organization.users.exists()
        ):
            return self.UNUSABLE
        if user is None or not user.is_authenticated:
            return self.SIGNED_OUT
        if invitation.organization.users.filter(pk=user.pk).exists():
            return self.MEMBER
        if self.holds_address(user, invitation.invitee_identifier):
            return self.OPEN
        if self.holds_unconfirmed(user, invitation.invitee_identifier):
            return self.UNCONFIRMED
        return self.OTHER_ADDRESS

    def accept(self, guid, user) -> str:
        """Make the person a member if they may accept the invitation.

        The state is read again inside a transaction that locks the invitation,
        so two requests cannot both accept it. On a database that cannot lock
        one table of a join, the organisation's row is locked with it. A person
        who becomes a member in between is read as already one.

        Args:
            guid: The link's identifier.
            user: The signed-in person accepting.

        Returns:
            ``JOINED`` when the person became a member with the member role,
            otherwise the state that stopped them.
        """
        try:
            with transaction.atomic():
                try:
                    invitation = (
                        self.invitation_model.objects.select_for_update(
                            of=("self",)
                            if connection.features.has_select_for_update_of
                            else ()
                        )
                        .select_related("organization")
                        .get(guid=str(guid))
                    )
                except self.invitation_model.DoesNotExist:
                    invitation = None
                state = self.get_state(invitation, user)
                if state != self.OPEN or invitation is None:
                    return state
                invitation.activate(user)
        except IntegrityError:
            return self.MEMBER
        return self.JOINED
