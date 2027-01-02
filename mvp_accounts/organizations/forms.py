"""The forms on the organisation pages.

Only a project that routes ``mvp_accounts.organizations.urls`` ever imports this
module, which is why it may import django-organizations.
"""

import unicodedata

from django import forms
from django.utils.translation import gettext_lazy as _
from organizations.models import Organization
from organizations.utils import create_organization


class OrganizationForm(forms.ModelForm):
    """Ask for an organisation's name, to create it or to rename it.

    Names need not be unique. Creating goes through ``create``, which makes the
    person the owner. Renaming gives the form the organisation and calls
    ``save``.
    """

    class Meta:
        model = Organization
        fields = ["name"]

    def clean_name(self) -> str:
        """Refuse a name that holds a control character.

        Returns:
            The trimmed name.

        Raises:
            ValidationError: The name holds a control character, such as a
                line break or a tab.
        """
        name: str = self.cleaned_data["name"]
        if any(unicodedata.category(character) == "Cc" for character in name):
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
