"""Models the demo keeps its users, phone numbers and sent messages in."""

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from mvp.models import PreferencesMixin


class User(PreferencesMixin, AbstractUser):
    """The demo's user: Django's own, plus the preferences django-mvp keeps."""

    class Meta:
        verbose_name = "user"
        verbose_name_plural = "users"


class PhoneNumber(models.Model):
    """A person's phone number, kept for the demo's account adapter."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="phone_number",
        verbose_name="user",
        help_text="The account this number belongs to.",
    )
    number = models.CharField(
        max_length=32,
        unique=True,
        verbose_name="number",
        help_text="The number in international format, for example +4915112345678.",
    )
    verified = models.BooleanField(
        default=False,
        verbose_name="verified",
        help_text="Whether the person has entered the code sent to this number.",
    )

    class Meta:
        verbose_name = "phone number"
        verbose_name_plural = "phone numbers"

    def __str__(self) -> str:
        """Return the number."""
        return self.number


class SentMessage(models.Model):
    """An email or text message the demo would have sent.

    A development server would print these to the console, which a reviewer
    opening the demo in a browser cannot see. Keeping them lets the outbox
    page show the link or code a page is waiting for.
    """

    recipient = models.CharField(
        max_length=254,
        verbose_name="recipient",
        help_text="The address or phone number it was sent to.",
    )
    subject = models.CharField(
        max_length=255,
        verbose_name="subject",
        help_text="The email's subject, or 'Text message'.",
    )
    body = models.TextField(
        verbose_name="body",
        help_text="The message as it would have been sent.",
    )
    sent_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name="sent at",
        help_text="When it was sent. The outbox lists the newest first.",
    )

    class Meta:
        ordering = ["-sent_at"]
        verbose_name = "sent message"
        verbose_name_plural = "sent messages"

    def __str__(self) -> str:
        """Return the subject and the recipient."""
        return f"{self.subject} → {self.recipient}"
