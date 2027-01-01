"""The mirror of ``tests/factories.py``: the factories build what they claim to."""

from datetime import timedelta

from django.utils import timezone
from django_mcpz.oauth.models import Client
from django_mcpz.tokens import sha256_hex
from knox.auth import TokenAuthentication
from knox.crypto import hash_token

from tests.factories import (
    AccessTokenFactory,
    AuthorizationCodeFactory,
    AuthTokenFactory,
    ClientFactory,
    RefreshTokenFactory,
    UserFactory,
)


class TestAuthTokenFactory:
    def test_it_builds_a_token_for_a_saved_user(self, auth_token) -> None:
        assert auth_token.pk
        assert auth_token.user.pk

    def test_the_instance_keeps_the_complete_value(self, auth_token) -> None:
        assert hash_token(auth_token.token) == auth_token.digest
        assert auth_token.token.startswith(auth_token.token_key)

    def test_the_value_signs_in_as_the_user_the_token_belongs_to(
        self, auth_token
    ) -> None:
        user, signed_in_with = TokenAuthentication().authenticate_credentials(
            auth_token.token.encode()
        )

        assert user == auth_token.user
        assert signed_in_with == auth_token

    def test_a_user_can_be_given(self, db) -> None:
        user = UserFactory()

        assert AuthTokenFactory(user=user).user == user

    def test_two_tokens_have_different_values(self, db) -> None:
        first, second = AuthTokenFactory.create_batch(2)

        assert first.token != second.token

    def test_a_token_expires_in_the_future_by_default(self, auth_token) -> None:
        assert auth_token.expiry > timezone.now()

    def test_an_expiry_can_be_given(self, db) -> None:
        expiry = timezone.now() - timedelta(days=2)

        token = AuthTokenFactory(expiry=expiry)
        token.refresh_from_db()

        assert token.expiry == expiry

    def test_no_expiry_can_be_given(self, db) -> None:
        token = AuthTokenFactory(expiry=None)
        token.refresh_from_db()

        assert token.expiry is None

    def test_a_created_time_can_be_given(self, db) -> None:
        created = timezone.now() - timedelta(days=10)

        token = AuthTokenFactory(created=created)
        token.refresh_from_db()

        assert token.created == created

    def test_overriding_created_leaves_the_value_working(self, db) -> None:
        token = AuthTokenFactory(created=timezone.now() - timedelta(days=10))

        user, _ = TokenAuthentication().authenticate_credentials(token.token.encode())

        assert user == token.user


class TestClientFactory:
    def test_it_builds_a_saved_client(self, db) -> None:
        assert ClientFactory().pk

    def test_two_clients_have_different_ids(self, db) -> None:
        first, second = ClientFactory.create_batch(2)

        assert first.client_id != second.client_id

    def test_the_published_fixture_is_a_metadata_client(self, published_client) -> None:
        assert published_client.kind == Client.Kind.METADATA
        assert published_client.client_id.startswith("https://")

    def test_the_registered_fixture_is_a_registered_client(
        self, registered_client
    ) -> None:
        assert registered_client.kind == Client.Kind.REGISTERED


class TestAuthorizationCodeFactory:
    def test_it_builds_a_code_that_has_not_been_used(self, db) -> None:
        code = AuthorizationCodeFactory()

        assert code.pk
        assert code.used_at is None
        assert code.expires_at > timezone.now()

    def test_it_takes_a_used_moment(self, db) -> None:
        used_at = timezone.now() - timedelta(minutes=1)

        code = AuthorizationCodeFactory(used_at=used_at)
        code.refresh_from_db()

        assert code.used_at == used_at


class TestAccessTokenFactory:
    def test_the_instance_keeps_the_value_the_digest_comes_from(self, db) -> None:
        token = AccessTokenFactory()

        assert sha256_hex(token.value) == token.digest

    def test_it_is_valid_by_default(self, db) -> None:
        assert AccessTokenFactory().is_valid

    def test_it_takes_a_user_and_a_client(self, db, published_client) -> None:
        user = UserFactory()

        token = AccessTokenFactory(user=user, client=published_client)

        assert (token.user, token.client) == (user, published_client)

    def test_a_revoked_moment_makes_it_invalid(self, db) -> None:
        assert not AccessTokenFactory(revoked_at=timezone.now()).is_valid

    def test_an_expiry_in_the_past_makes_it_invalid(self, db) -> None:
        expires_at = timezone.now() - timedelta(minutes=1)

        assert not AccessTokenFactory(expires_at=expires_at).is_valid

    def test_a_created_moment_can_be_given(self, db) -> None:
        created_at = timezone.now() - timedelta(days=3)

        token = AccessTokenFactory(created_at=created_at)
        token.refresh_from_db()

        assert token.created_at == created_at


class TestRefreshTokenFactory:
    def test_it_belongs_to_an_access_token_of_the_same_person_and_client(
        self, db
    ) -> None:
        token = RefreshTokenFactory()

        assert token.access_token.user == token.user
        assert token.access_token.client == token.client

    def test_the_instance_keeps_the_value_the_digest_comes_from(self, db) -> None:
        token = RefreshTokenFactory()

        assert sha256_hex(token.value) == token.digest

    def test_two_tokens_have_different_digests_on_both_sides(self, db) -> None:
        first, second = RefreshTokenFactory.create_batch(2)

        assert first.digest != second.digest
        assert first.access_token.digest != second.access_token.digest

    def test_it_is_unused_by_default(self, db) -> None:
        assert RefreshTokenFactory().used_at is None

    def test_a_used_moment_can_be_given(self, db) -> None:
        used_at = timezone.now()

        token = RefreshTokenFactory(used_at=used_at)
        token.refresh_from_db()

        assert token.used_at == used_at
