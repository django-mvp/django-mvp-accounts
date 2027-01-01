"""The mirror of ``mvp_accounts/integrations/mcp/connections.py``."""

from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from django_mcpz.oauth.auth import oauth_auth

from mvp_accounts.integrations.mcp.clients import ClientKind
from mvp_accounts.integrations.mcp.connections import Connection
from tests.factories import (
    DAY,
    HOUR,
    ClientFactory,
    UserFactory,
    approve,
    issue,
)


@pytest.fixture
def person(db):
    return UserFactory()


class TestForUser:
    def test_a_client_holding_a_live_access_token_is_listed(self, person) -> None:
        client = ClientFactory()
        issue(approve(person, client))

        assert [c.client for c in Connection.for_user(person)] == [client]

    def test_an_approval_whose_code_was_never_exchanged_is_not_listed(
        self, person
    ) -> None:
        approve(person, ClientFactory(), exchanged=False)

        assert Connection.for_user(person) == []

    def test_a_client_whose_tokens_are_revoked_is_not_listed(self, person) -> None:
        access, refresh = issue(approve(person, ClientFactory()))
        access.revoke()
        refresh.revoke()

        assert Connection.for_user(person) == []

    def test_a_client_whose_tokens_have_expired_is_not_listed(self, person) -> None:
        past = timezone.now() - HOUR
        access, refresh = issue(approve(person, ClientFactory()))
        type(access).objects.filter(pk=access.pk).update(expires_at=past)
        type(refresh).objects.filter(pk=refresh.pk).update(expires_at=past)

        assert Connection.for_user(person) == []

    def test_an_expired_access_token_with_a_live_refresh_token_is_listed(
        self, person
    ) -> None:
        client = ClientFactory()
        access, _ = issue(approve(person, client))
        type(access).objects.filter(pk=access.pk).update(
            expires_at=timezone.now() - HOUR
        )

        assert [c.client for c in Connection.for_user(person)] == [client]

    def test_a_used_refresh_token_does_not_keep_a_client_listed(self, person) -> None:
        access, refresh = issue(approve(person, ClientFactory()))
        type(access).objects.filter(pk=access.pk).update(
            expires_at=timezone.now() - HOUR
        )
        type(refresh).objects.filter(pk=refresh.pk).update(used_at=timezone.now())

        assert Connection.for_user(person) == []

    def test_a_client_approved_twice_is_one_connection(self, person) -> None:
        client = ClientFactory()
        issue(approve(person, client))
        issue(approve(person, client, created_at=timezone.now() - HOUR))

        assert [c.client for c in Connection.for_user(person)] == [client]

    def test_another_persons_connections_are_not_listed(self, person) -> None:
        issue(approve(UserFactory(), ClientFactory()))

        assert Connection.for_user(person) == []

    def test_the_newest_connection_comes_first(self, person) -> None:
        old, new = ClientFactory(), ClientFactory()
        issue(approve(person, old, created_at=timezone.now() - 3 * DAY))
        issue(approve(person, new, created_at=timezone.now() - DAY))

        assert [c.client for c in Connection.for_user(person)] == [new, old]


class TestForUserWithoutCodes:
    """A token outlives its authorization code when something else deletes the code."""

    def test_a_client_whose_code_was_deleted_is_still_listed(self, person) -> None:
        client = ClientFactory()
        code = approve(person, client)
        issue(code)
        code.delete()

        assert [c.client for c in Connection.for_user(person)] == [client]

    def test_connected_falls_back_to_the_earliest_live_token(self, person) -> None:
        client = ClientFactory()
        code = approve(person, client)
        first = timezone.now() - 3 * DAY
        newest = timezone.now() - DAY
        issue(code, created_at=first)
        issue(code, created_at=newest)
        code.delete()

        [connection] = Connection.for_user(person)

        assert connection.connected_at == first
        assert connection.last_active_at == newest

    def test_a_client_with_no_code_is_named_by_its_name_or_id(self, person) -> None:
        client = ClientFactory(name="")
        code = approve(person, client)
        issue(code)
        code.delete()

        [connection] = Connection.for_user(person)

        assert connection.redirect_hosts == []
        assert connection.name == client.client_id


class TestMoments:
    def test_connected_is_when_the_first_approval_completed(self, person) -> None:
        client = ClientFactory()
        first = timezone.now() - 5 * DAY
        issue(approve(person, client, created_at=first))
        issue(approve(person, client, created_at=timezone.now() - DAY))

        [connection] = Connection.for_user(person)

        assert connection.connected_at == first

    def test_last_active_is_the_newest_token_issued(self, person) -> None:
        client = ClientFactory()
        newest = timezone.now() - timedelta(minutes=5)
        issue(approve(person, client), created_at=timezone.now() - 2 * HOUR)
        issue(approve(person, client), created_at=newest)

        [connection] = Connection.for_user(person)

        assert connection.last_active_at == newest


class TestQueryCount:
    def test_the_queries_do_not_grow_with_the_number_of_assistants(
        self, person, django_assert_num_queries
    ) -> None:
        issue(approve(person, ClientFactory()))
        with CaptureQueriesContext(connection) as one:
            Connection.for_user(person)
        for _ in range(2):
            issue(approve(person, ClientFactory()))

        with django_assert_num_queries(len(one)):
            assert len(Connection.for_user(person)) == 3


class TestGet:
    def test_it_returns_the_persons_connection_to_a_client(self, person) -> None:
        client = ClientFactory()
        issue(approve(person, client))

        assert Connection.get(person, client.pk).client == client

    def test_it_returns_nothing_for_a_client_that_is_not_a_connection(
        self, person
    ) -> None:
        assert Connection.get(person, ClientFactory().pk) is None

    def test_it_returns_nothing_for_another_persons_connection(self, person) -> None:
        client = ClientFactory()
        issue(approve(UserFactory(), client))

        assert Connection.get(person, client.pk) is None

    def test_a_key_given_as_text_is_understood(self, person) -> None:
        client = ClientFactory()
        issue(approve(person, client))

        assert Connection.get(person, str(client.pk)).pk == client.pk


class TestConnection:
    def test_a_named_client_is_named(self, person) -> None:
        issue(approve(person, ClientFactory(name="Helper")))

        [connection] = Connection.for_user(person)

        assert connection.name == "Helper"

    def test_a_client_with_no_name_is_named_by_the_host_it_returns_to(
        self, person
    ) -> None:
        client = ClientFactory(name="")
        issue(approve(person, client, redirect_uri="https://claude-connect.app/cb"))

        [connection] = Connection.for_user(person)

        assert connection.name == "claude-connect.app"

    def test_every_host_the_client_returned_to_is_kept_once(self, person) -> None:
        client = ClientFactory()
        for path in ("one", "two"):
            issue(approve(person, client, redirect_uri=f"https://a.example/{path}"))
        issue(approve(person, client, redirect_uri="https://b.example/one"))

        [connection] = Connection.for_user(person)

        assert sorted(connection.redirect_hosts) == ["a.example", "b.example"]

    def test_a_published_client_reads_as_published_with_its_publisher(
        self, person, published_client
    ) -> None:
        issue(approve(person, published_client))

        [connection] = Connection.for_user(person)

        assert connection.kind is ClientKind.PUBLISHED
        assert connection.publisher == "assistant.example.com"
        assert not connection.is_local

    def test_a_client_returning_to_this_computer_is_local(self, person) -> None:
        issue(approve(person, ClientFactory(), redirect_uri="http://localhost:9/cb"))

        [connection] = Connection.for_user(person)

        assert connection.kind is ClientKind.LOCAL
        assert connection.is_local

    def test_a_client_returning_to_another_site_is_self_registered(
        self, person, registered_client
    ) -> None:
        issue(approve(person, registered_client))

        [connection] = Connection.for_user(person)

        assert connection.kind is ClientKind.SELF_REGISTERED
        assert connection.publisher == ""


class TestDisconnect:
    def test_every_token_of_both_approvals_is_revoked(self, person) -> None:
        client = ClientFactory()
        tokens = [token for _ in range(2) for token in issue(approve(person, client))]

        Connection.get(person, client.pk).disconnect()

        for token in tokens:
            token.refresh_from_db()
            assert token.revoked_at is not None
        assert Connection.for_user(person) == []

    def test_another_clients_tokens_are_untouched(self, person) -> None:
        client, other = ClientFactory(), ClientFactory()
        issue(approve(person, client))
        kept = issue(approve(person, other))

        Connection.get(person, client.pk).disconnect()

        for token in kept:
            token.refresh_from_db()
            assert token.revoked_at is None

    def test_another_persons_tokens_for_the_same_client_are_untouched(
        self, person
    ) -> None:
        client = ClientFactory()
        issue(approve(person, client))
        kept = issue(approve(UserFactory(), client))

        Connection.get(person, client.pk).disconnect()

        for token in kept:
            token.refresh_from_db()
            assert token.revoked_at is None

    def test_a_token_already_revoked_keeps_its_first_time(self, person) -> None:
        client = ClientFactory()
        first = timezone.now() - DAY
        access, refresh = issue(approve(person, client))
        type(access).objects.filter(pk=access.pk).update(revoked_at=first)
        connection = Connection.get(person, client.pk)

        connection.disconnect()

        access.refresh_from_db()
        refresh.refresh_from_db()
        assert access.revoked_at == first
        assert refresh.revoked_at is not None

    def test_it_writes_nothing_but_the_revocation_and_expiry_times(
        self, person
    ) -> None:
        client = ClientFactory()
        code = approve(person, client)
        access, refresh = issue(code)
        before = {
            model: list(model.objects.order_by("pk").values())
            for model in (type(access), type(refresh), type(code), type(client))
        }
        connection = Connection.get(person, client.pk)

        connection.disconnect()

        for model, rows in before.items():
            after = list(model.objects.order_by("pk").values())
            changed = {
                key
                for old, new in zip(rows, after, strict=True)
                for key in old
                if old[key] != new[key]
            }
            assert changed <= {"revoked_at", "expires_at"}

    def test_a_client_whose_code_was_deleted_can_be_disconnected(self, person) -> None:
        client = ClientFactory()
        code = approve(person, client)
        access, refresh = issue(code)
        code.delete()

        Connection.get(person, client.pk).disconnect()

        for token in (access, refresh):
            token.refresh_from_db()
            assert token.revoked_at is not None

    def test_an_approval_not_yet_exchanged_can_no_longer_be_exchanged(
        self, person
    ) -> None:
        client = ClientFactory()
        issue(approve(person, client))
        pending = approve(person, client, exchanged=False)
        other = approve(UserFactory(), client, exchanged=False)
        connection = Connection.get(person, client.pk)

        connection.disconnect()

        pending.refresh_from_db()
        other.refresh_from_db()
        assert pending.expires_at <= timezone.now()
        assert pending.used_at is None
        assert other.expires_at > timezone.now()

    def test_the_revoked_access_token_is_refused_by_the_mcp_server_check(
        self, person, rf
    ) -> None:
        access, refresh = issue(approve(person, ClientFactory()))
        request = rf.get(
            "/mcp", secure=True, HTTP_AUTHORIZATION=f"Bearer {access.value}"
        )
        assert oauth_auth(request) is None

        Connection.get(person, access.client.pk).disconnect()

        request = rf.get(
            "/mcp", secure=True, HTTP_AUTHORIZATION=f"Bearer {access.value}"
        )
        assert oauth_auth(request).status_code == 401

    def test_the_revoked_refresh_token_cannot_be_exchanged(
        self, person, client
    ) -> None:
        refresh = issue(approve(person, ClientFactory()))[1]
        connection = Connection.get(person, refresh.client.pk)
        data = {
            "grant_type": "refresh_token",
            "client_id": refresh.client.client_id,
            "refresh_token": refresh.value,
        }
        url = reverse("django_mcpz_oauth:token")

        connection.disconnect()

        response = client.post(url, data)
        assert response.status_code == 400
        assert response.json()["error"] == "invalid_grant"
