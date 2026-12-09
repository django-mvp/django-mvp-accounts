"""The mirror of ``mvp_accounts/integrations/mcp/views.py``."""

from django.urls import reverse


class TestAssistantView:
    def test_someone_not_signed_in_is_sent_to_sign_in(self, client, db) -> None:
        path = reverse("account_assistant")

        response = client.get(path)

        assert response.status_code == 302
        assert response["Location"] == f"{reverse('account_login')}?next={path}"

    def test_a_signed_in_person_sees_the_page(self, signed_in_client) -> None:
        response = signed_in_client.get(reverse("account_assistant"))

        assert response.status_code == 200
        assert b"data-connections" in response.content

    def test_the_page_is_never_cached(self, signed_in_client) -> None:
        response = signed_in_client.get(reverse("account_assistant"))

        assert "no-store" in response["Cache-Control"]
