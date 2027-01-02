"""The mirror of ``mvp_accounts/organizations/backends.py``."""

from email.utils import parseaddr

import pytest
from django.db import transaction
from django.urls import reverse
from organizations.models import OrganizationInvitation

from mvp_accounts.organizations.backends import InvitationBackend
from tests.factories import InvitationFactory, OrganizationFactory

LAYOUT = 'class="mvp-email-card'


@pytest.fixture
def backend() -> InvitationBackend:
    return InvitationBackend()


@pytest.fixture
def request_for(rf):
    """A secure request from ``user``, the way the pages send one."""

    def build(user):
        request = rf.get("/", secure=True)
        request.user = user
        return request

    return build


def pending_for(organization) -> list[OrganizationInvitation]:
    return list(
        OrganizationInvitation.objects.filter(
            organization=organization, invitee__isnull=True
        ).order_by("pk")
    )


class TestInvitationBackendInvite:
    def test_it_keeps_a_pending_invitation_for_the_trimmed_lower_case_address(
        self,
        backend,
        request_for,
        organization_roles,
        django_capture_on_commit_callbacks,
    ) -> None:
        roles = organization_roles

        with django_capture_on_commit_callbacks(execute=True):
            invitation = backend.invite(
                request_for(roles.admin),
                roles.organization,
                "  New.Person@Example.COM ",
                roles.admin,
            )

        assert invitation.invitee_identifier == "new.person@example.com"
        assert invitation.invitee is None
        assert invitation.invited_by == roles.admin
        assert pending_for(roles.organization) == [invitation]

    def test_it_sends_one_multipart_email_only_once_the_write_commits(
        self,
        backend,
        request_for,
        organization_roles,
        mailoutbox,
        django_capture_on_commit_callbacks,
        settings,
    ) -> None:
        roles = organization_roles
        request = request_for(roles.admin)

        with django_capture_on_commit_callbacks() as callbacks:
            invitation = backend.invite(
                request, roles.organization, "new@example.com", roles.admin
            )
        assert mailoutbox == []
        for callback in callbacks:
            callback()

        link = request.build_absolute_uri(
            reverse("account_organization_invitation", args=[invitation.guid])
        )
        [message] = mailoutbox
        [(html, kind)] = message.alternatives
        assert message.to == ["new@example.com"]
        assert (
            parseaddr(message.from_email)[1]
            == parseaddr(settings.DEFAULT_FROM_EMAIL)[1]
        )
        assert message.reply_to == []
        assert kind == "text/html"
        assert LAYOUT in html
        assert link in message.body
        assert link in html
        assert roles.organization.name in message.body
        assert roles.organization.name in html

    def test_the_inviter_is_named_by_their_full_name(
        self,
        backend,
        request_for,
        organization_roles,
        mailoutbox,
        django_capture_on_commit_callbacks,
    ) -> None:
        roles = organization_roles
        roles.admin.first_name, roles.admin.last_name = "Ada", "Lovelace"
        roles.admin.save()

        with django_capture_on_commit_callbacks(execute=True):
            backend.invite(
                request_for(roles.admin),
                roles.organization,
                "a@example.com",
                roles.admin,
            )

        assert "Ada Lovelace" in mailoutbox[0].body

    def test_an_inviter_with_no_name_is_named_by_their_email_address(
        self,
        backend,
        request_for,
        organization_roles,
        mailoutbox,
        django_capture_on_commit_callbacks,
    ) -> None:
        roles = organization_roles

        with django_capture_on_commit_callbacks(execute=True):
            backend.invite(
                request_for(roles.admin),
                roles.organization,
                "a@example.com",
                roles.admin,
            )

        assert roles.admin.email in mailoutbox[0].body

    def test_an_address_already_pending_keeps_its_invitation_and_gets_the_email_again(
        self,
        backend,
        request_for,
        organization_roles,
        mailoutbox,
        django_capture_on_commit_callbacks,
    ) -> None:
        roles = organization_roles
        request = request_for(roles.admin)

        with django_capture_on_commit_callbacks(execute=True):
            first = backend.invite(
                request, roles.organization, "a@example.com", roles.admin
            )
        with django_capture_on_commit_callbacks(execute=True):
            second = backend.invite(
                request, roles.organization, "A@Example.com", roles.admin
            )

        assert second == first
        assert pending_for(roles.organization) == [first]
        assert len(mailoutbox) == 2

    def test_another_organisation_gets_an_invitation_of_its_own(
        self,
        backend,
        request_for,
        organization_roles,
        django_capture_on_commit_callbacks,
    ) -> None:
        roles = organization_roles
        other = OrganizationFactory(owner=roles.admin)

        with django_capture_on_commit_callbacks(execute=True):
            first = backend.invite(
                request_for(roles.admin),
                roles.organization,
                "a@example.com",
                roles.admin,
            )
            second = backend.invite(
                request_for(roles.admin), other, "a@example.com", roles.admin
            )

        assert first != second

    def test_a_rolled_back_write_sends_nothing_and_keeps_no_invitation(
        self,
        backend,
        request_for,
        organization_roles,
        mailoutbox,
        django_capture_on_commit_callbacks,
    ) -> None:
        roles = organization_roles

        with (
            django_capture_on_commit_callbacks(execute=True),
            pytest.raises(RuntimeError),
            transaction.atomic(),
        ):
            backend.invite(
                request_for(roles.admin),
                roles.organization,
                "a@example.com",
                roles.admin,
            )
            raise RuntimeError

        assert mailoutbox == []
        assert pending_for(roles.organization) == []

    def test_an_email_that_cannot_be_prepared_leaves_no_invitation(
        self,
        backend,
        request_for,
        organization_roles,
        mailoutbox,
        monkeypatch,
        django_capture_on_commit_callbacks,
    ) -> None:
        roles = organization_roles

        def fail(*args, **kwargs):
            raise RuntimeError

        monkeypatch.setattr(InvitationBackend, "build_message", fail)

        with (
            django_capture_on_commit_callbacks(execute=True),
            pytest.raises(RuntimeError),
        ):
            backend.invite(
                request_for(roles.admin),
                roles.organization,
                "a@example.com",
                roles.admin,
            )

        assert mailoutbox == []
        assert pending_for(roles.organization) == []

    def test_it_serves_no_urls(self, backend) -> None:
        assert backend.get_urls() == []


class TestInvitationBackendRemind:
    def test_it_sends_the_invitation_email_again_on_commit_and_changes_nothing(
        self,
        backend,
        request_for,
        organization_roles,
        mailoutbox,
        django_capture_on_commit_callbacks,
    ) -> None:
        roles = organization_roles
        invitation = InvitationFactory(
            organization=roles.organization, invited_by=roles.owner
        )
        before = list(OrganizationInvitation.objects.values())
        request = request_for(roles.admin)

        with django_capture_on_commit_callbacks() as callbacks:
            backend.remind(request, invitation)
        assert mailoutbox == []
        for callback in callbacks:
            callback()

        link = request.build_absolute_uri(
            reverse("account_organization_invitation", args=[invitation.guid])
        )
        [message] = mailoutbox
        assert message.to == [invitation.invitee_identifier]
        assert link in message.body
        assert list(OrganizationInvitation.objects.values()) == before
