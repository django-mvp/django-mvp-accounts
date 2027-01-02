"""The mirror of ``mvp_accounts/organizations/backends.py``."""

import uuid
from email.utils import parseaddr

import pytest
from bs4 import BeautifulSoup
from django.apps import apps
from django.contrib.auth.models import AnonymousUser
from django.db import IntegrityError, connection, transaction
from django.urls import reverse
from organizations.models import OrganizationInvitation

from mvp_accounts.organizations.backends import InvitationBackend
from tests.factories import (
    EmailAddressFactory,
    InvitationFactory,
    OrganizationFactory,
    UserFactory,
)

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

    def test_the_html_part_links_to_the_invitation_from_its_button_and_beneath_it(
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
            invitation = backend.invite(
                request, roles.organization, "new@example.com", roles.admin
            )

        link = request.build_absolute_uri(
            reverse("account_organization_invitation", args=[invitation.guid])
        )
        [(html, _)] = mailoutbox[0].alternatives
        hrefs = [
            a["href"] for a in BeautifulSoup(html, "html.parser").select("a[href]")
        ]
        # The button, and the address written out beneath it.
        assert hrefs.count(link) == 2

    def test_the_html_sentence_names_the_inviter_and_the_organisation_together(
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

        [(html, _)] = mailoutbox[0].alternatives
        sentence = BeautifulSoup(html, "html.parser").find(
            string=lambda text: text and "Ada Lovelace" in text
        )
        assert roles.organization.name in sentence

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


class TestInvitationBackendGetPending:
    def test_an_invitation_stored_in_another_case_is_found_for_the_address(
        self, backend, db
    ) -> None:
        invitation = InvitationFactory(invitee_identifier="Mixed.Case@Example.com")

        found = backend.get_pending(invitation.organization, "mixed.case@example.com")

        assert found == invitation

    def test_an_invitation_already_accepted_is_not_pending(self, backend, db) -> None:
        accepted = InvitationFactory(invitee=UserFactory())

        found = backend.get_pending(accepted.organization, accepted.invitee_identifier)

        assert found is None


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


def holder_of(address: str, verified: bool = True):
    """A person whose account lists ``address``, confirmed or not."""
    return EmailAddressFactory(
        email=address, user=UserFactory(email=address), verified=verified
    ).user


class TestInvitationBackendGetState:
    def test_a_visitor_who_is_not_signed_in_is_signed_out(self, backend, db) -> None:
        invitation = InvitationFactory()

        assert backend.get_state(invitation, AnonymousUser()) == backend.SIGNED_OUT
        assert backend.get_state(invitation, None) == backend.SIGNED_OUT

    def test_the_person_holding_the_address_may_accept(self, backend, db) -> None:
        invitation = InvitationFactory(invitee_identifier="Mixed.Case@example.com")

        state = backend.get_state(invitation, holder_of("mixed.case@example.com"))

        assert state == backend.OPEN

    def test_another_address_may_not_accept(self, backend, db) -> None:
        invitation = InvitationFactory()

        state = backend.get_state(invitation, holder_of("someone.else@example.com"))

        assert state == backend.OTHER_ADDRESS

    def test_the_address_held_unconfirmed_is_told_to_confirm_it(
        self, backend, db
    ) -> None:
        invitation = InvitationFactory(invitee_identifier="invited@example.com")

        state = backend.get_state(
            invitation, holder_of("INVITED@example.com", verified=False)
        )

        assert state == backend.UNCONFIRMED

    def test_a_member_is_already_a_member_while_the_invitation_is_open(
        self, backend, organization_roles
    ) -> None:
        roles = organization_roles
        invitation = InvitationFactory(
            organization=roles.organization, invitee_identifier=roles.member.email
        )

        assert backend.get_state(invitation, roles.member) == backend.MEMBER

    @pytest.mark.parametrize("reason", ["none", "accepted", "inactive"])
    def test_an_invitation_that_cannot_be_used_is_unusable_for_everyone(
        self, backend, db, reason
    ) -> None:
        invitee = holder_of("invited@example.com")
        invitation = InvitationFactory(invitee_identifier="invited@example.com")
        if reason == "accepted":
            invitation.invitee = invitee
        if reason == "inactive":
            invitation.organization.is_active = False
        if reason == "none":
            invitation = None

        states = {
            backend.get_state(invitation, user) for user in (invitee, AnonymousUser())
        }

        assert states == {backend.UNUSABLE}

    def test_an_organisation_with_nobody_left_is_unusable(
        self, backend, organization_roles
    ) -> None:
        roles = organization_roles
        invitation = InvitationFactory(
            organization=roles.organization, invitee_identifier="invited@example.com"
        )
        roles.organization.organization_users.all().delete()

        state = backend.get_state(invitation, holder_of("invited@example.com"))

        assert state == backend.UNUSABLE


class TestInvitationBackendHoldsAddress:
    def test_allauth_counts_only_a_confirmed_address_in_any_case(
        self, backend, db
    ) -> None:
        confirmed = holder_of("one@example.com")
        unconfirmed = holder_of("two@example.com", verified=False)

        assert backend.holds_address(confirmed, "ONE@example.com")
        assert not backend.holds_address(unconfirmed, "two@example.com")
        assert not backend.holds_address(confirmed, "two@example.com")

    def test_without_allauth_the_accounts_own_email_is_the_address_held(
        self, backend, db, monkeypatch
    ) -> None:
        person = UserFactory(email="Own.Address@example.com")
        monkeypatch.setattr(apps, "is_installed", lambda name: False)

        assert backend.holds_address(person, "own.address@EXAMPLE.com")
        assert not backend.holds_address(person, "other@example.com")
        assert backend.get_state(
            InvitationFactory(invitee_identifier="own.address@example.com"), person
        ) == (backend.OPEN)


class TestInvitationBackendAccept:
    def test_the_invited_person_becomes_a_member_and_the_invitation_is_used(
        self, backend, organization_roles
    ) -> None:
        roles = organization_roles
        invitee = holder_of("invited@example.com")
        invitation = InvitationFactory(
            organization=roles.organization, invitee_identifier="invited@example.com"
        )

        result = backend.accept(invitation.guid, invitee)

        membership = roles.organization.organization_users.get(user=invitee)
        invitation.refresh_from_db()
        assert result == backend.JOINED
        assert not membership.is_admin
        assert not hasattr(membership, "organization_owner")
        assert invitation.invitee == invitee

    def test_accepting_again_changes_nothing(self, backend, organization_roles) -> None:
        roles = organization_roles
        invitee = holder_of("invited@example.com")
        invitation = InvitationFactory(
            organization=roles.organization, invitee_identifier="invited@example.com"
        )
        backend.accept(invitation.guid, invitee)
        before = list(roles.organization.organization_users.values())

        result = backend.accept(invitation.guid, invitee)

        assert result == backend.UNUSABLE
        assert list(roles.organization.organization_users.values()) == before

    @pytest.mark.parametrize("held", ["other", "unconfirmed"])
    def test_a_person_who_does_not_hold_the_address_cannot_accept(
        self, backend, organization_roles, held
    ) -> None:
        roles = organization_roles
        invitation = InvitationFactory(
            organization=roles.organization, invitee_identifier="invited@example.com"
        )
        person = (
            holder_of("other@example.com")
            if held == "other"
            else holder_of("invited@example.com", verified=False)
        )

        result = backend.accept(invitation.guid, person)

        invitation.refresh_from_db()
        assert result != backend.JOINED
        assert invitation.invitee is None
        assert not roles.organization.users.filter(pk=person.pk).exists()

    def test_a_concurrent_accept_is_read_as_already_a_member(
        self, backend, organization_roles, monkeypatch
    ) -> None:
        roles = organization_roles
        invitee = holder_of("invited@example.com")
        invitation = InvitationFactory(
            organization=roles.organization, invitee_identifier="invited@example.com"
        )

        def lose_the_race(self, user):
            raise IntegrityError

        monkeypatch.setattr(OrganizationInvitation, "activate", lose_the_race)

        result = backend.accept(invitation.guid, invitee)

        invitation.refresh_from_db()
        assert result == backend.MEMBER
        assert invitation.invitee is None

    def test_a_link_that_names_nothing_is_unusable(self, backend, db) -> None:
        result = backend.accept(uuid.uuid4(), holder_of("invited@example.com"))

        assert result == backend.UNUSABLE

    def test_it_accepts_where_the_database_cannot_lock_one_table_or_limit_a_lock(
        self, backend, organization_roles, monkeypatch
    ) -> None:
        roles = organization_roles
        invitee = holder_of("invited@example.com")
        invitation = InvitationFactory(
            organization=roles.organization, invitee_identifier="invited@example.com"
        )
        features = connection.features
        monkeypatch.setattr(features, "has_select_for_update", True)
        monkeypatch.setattr(features, "has_select_for_update_of", False)
        monkeypatch.setattr(features, "supports_select_for_update_with_limit", False)
        monkeypatch.setattr(
            connection.ops, "for_update_sql", lambda *args, **kwargs: "", raising=False
        )

        result = backend.accept(invitation.guid, invitee)

        assert result == backend.JOINED
