"""The forms on the organisation pages.

Only a project that routes ``mvp_accounts.organizations.urls`` ever imports this
module, which is why it may import django-organizations.
"""

import unicodedata
from typing import cast

from django import forms
from django.apps import apps
from django.utils.translation import gettext_lazy as _
from mvp_forms.widgets import TomSelect
from organizations.models import Organization, OrganizationOwner, OrganizationUser
from organizations.utils import create_organization

from mvp_accounts.utils import get_display_name


class OrganizationForm(forms.ModelForm):
    """Ask for an organisation's name, to create it or to rename it.

    Names need not be unique. Creating goes through ``create``, which makes the
    person the owner. Renaming gives the form the organisation and calls
    ``save``.

    Attributes:
        direction_controls: The characters that embed, override or isolate the
            direction of text, which a name cannot hold.
    """

    direction_controls = "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"

    class Meta:
        model = Organization
        fields = ["name"]

    def clean_name(self) -> str:
        """Refuse a name that holds a control character.

        Returns:
            The trimmed name.

        Raises:
            ValidationError: The name holds a control character, such as a
                line break or a tab, or one that changes the direction of the
                text around it.
        """
        name: str = self.cleaned_data["name"]
        if any(
            unicodedata.category(character) == "Cc"
            or character in self.direction_controls
            for character in name
        ):
            raise forms.ValidationError(
                _("The name cannot hold control characters."),
                code="control_characters",
            )
        return name

    def create(self, user) -> Organization:
        """Create the organisation with ``user`` as its owner and an admin.

        Args:
            user: The person creating it.

        Returns:
            The new organisation. Only meaningful once the form is valid.
        """
        organization: Organization = create_organization(
            user, self.cleaned_data["name"]
        )
        return organization


class InviteForm(forms.Form):
    """Ask for the email address to invite to an organisation.

    Args:
        organization: The organisation being invited to.

    Attributes:
        organization: The organisation being invited to.
    """

    address = forms.EmailField(label=_("Email address"))

    def __init__(self, *args, organization: Organization, **kwargs):
        """Remember the organisation, to refuse an address a member holds."""
        super().__init__(*args, **kwargs)
        self.organization = organization

    def clean_address(self) -> str:
        """Lower-case the address, and refuse one a member already holds.

        Returns:
            The address, trimmed and in lower case.

        Raises:
            ValidationError: A member's account email or confirmed allauth
                address is the same, in any case.
        """
        address: str = self.cleaned_data["address"].strip().lower()
        if self.is_held_by_a_member(address):
            raise forms.ValidationError(
                _("That person is already a member of this organisation."),
                code="already_member",
            )
        return address

    def is_held_by_a_member(self, address: str) -> bool:
        """Say whether a member of the organisation holds the address.

        Args:
            address: The email address, in any case.

        Returns:
            True when a member's account email, or an address allauth lists for
            them and they have confirmed, matches it.
        """
        members = self.organization.users.all()
        user_model = members.model
        field = user_model.get_email_field_name()
        if members.filter(**{f"{field}__iexact": address}).exists():
            return True
        if not apps.is_installed("allauth.account"):
            return False
        from allauth.account.models import EmailAddress

        return bool(
            EmailAddress.objects.filter(
                user__in=members, email__iexact=address, verified=True
            ).exists()
        )


class RoleForm(forms.Form):
    """Ask which role a member is to have: admin or plain member.

    The owner's role is not a choice. It moves only by handing ownership over.
    """

    ADMIN = "admin"
    MEMBER = "member"

    role = forms.ChoiceField(
        label=_("Role"),
        choices=[(ADMIN, _("Admin")), (MEMBER, _("Member"))],
    )


class SwitchForm(forms.Form):
    """Ask which organisation the person is to work in, and where to go after.

    ``next`` is not checked here: the view sends the person on only when it is
    an address on this site.
    """

    organization = forms.IntegerField(min_value=1, max_value=2**63 - 1)
    next = forms.CharField(required=False)


class HandoverForm(forms.Form):
    """Ask which other member is to become the organisation's owner.

    The choices are the organisation's members but the owner, by name, and a
    value that is not one of them is refused. The chosen value is the person's
    primary key, and the cleaned value is their membership.

    Args:
        organization: The organisation whose ownership is handed over.

    Attributes:
        organization: The organisation whose ownership is handed over.
        has_members: Whether the organisation has a member to hand it to.
    """

    member = forms.ChoiceField(
        label=_("New owner"),
        widget=TomSelect(placeholder=_("Search the members")),
    )

    def __init__(self, *args, organization: Organization, **kwargs):
        """Offer the organisation's other members, by name."""
        super().__init__(*args, **kwargs)
        self.organization = organization
        self.members = {
            str(membership.user_id): membership
            for membership in sorted(
                OrganizationUser.objects.filter(organization=organization)
                .exclude(
                    pk__in=OrganizationOwner.objects.filter(
                        organization=organization
                    ).values("organization_user")
                )
                .select_related("user"),
                key=lambda m: (get_display_name(m.user).casefold(), m.pk),
            )
        }
        cast("forms.ChoiceField", self.fields["member"]).choices = [
            ("", ""),
            *((value, self.label_of(m)) for value, m in self.members.items()),
        ]

    @property
    def has_members(self) -> bool:
        """Say whether there is a member to hand the organisation to."""
        return bool(self.members)

    @staticmethod
    def label_of(membership: OrganizationUser) -> str:
        """Name a member in the list: their name, with their address when it differs.

        Args:
            membership: The member.

        Returns:
            The name, and the email address in brackets when the person has a name.
        """
        name = get_display_name(membership.user)
        email = membership.user.email
        return name if name == email else f"{name} ({email})"

    def clean_member(self) -> OrganizationUser:
        """Return the chosen member's membership.

        Returns:
            The membership of the chosen person in this organisation.
        """
        return self.members[self.cleaned_data["member"]]
