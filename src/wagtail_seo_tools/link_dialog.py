"""Rel checkboxes in the External link dialog of the rich text editor.

Wagtail offers no hook for the form of this dialog, so the package extends the view
class of Wagtail. The test suite covers the dialog and shows when a Wagtail release
changes it.
"""

from django import forms
from django.utils.translation import gettext_lazy as _
from wagtail.admin.views.chooser import ExternalLinkView

from wagtail_seo_tools.links import add_rel_marker, split_rel_marker

REL_CHOICES = [
    ("sponsored", _("Sponsored: paid link or affiliate link")),
    ("ugc", _("User generated content: link written by a visitor")),
    ("nofollow", _("Nofollow: other link not meant as a recommendation")),
]


def add_rel_checkboxes():
    """Extend the dialog view with the rel checkboxes. A second call changes nothing."""
    view = ExternalLinkView
    if "rel" in view.form_class.base_fields:
        return

    class ExternalLinkRelForm(view.form_class):
        rel = forms.MultipleChoiceField(
            required=False,
            label=_("Link relationship"),
            choices=REL_CHOICES,
            widget=forms.CheckboxSelectMultiple,
        )

        def clean(self):
            cleaned_data = super().clean()
            url = cleaned_data.get("url")
            # Wagtail renders the rel only for links that start with http: or https:.
            if url and cleaned_data.get("rel") and not url.startswith(("http:", "https:")):
                self.add_error(
                    "rel",
                    _("A link relationship needs a full URL that starts with http:// or https://."),
                )
            return cleaned_data

    original_initial_data = view.get_initial_data
    original_result_data = view.get_result_data

    def get_initial_data(self):
        # Editing a link: show the URL without the marker and tick the matching boxes.
        data = original_initial_data(self)
        data["url"], data["rel"] = split_rel_marker(data["url"])
        return data

    def get_result_data(self):
        result = original_result_data(self)
        result["url"] = add_rel_marker(result["url"], self.form.cleaned_data["rel"])
        return result

    view.form_class = ExternalLinkRelForm
    view.get_initial_data = get_initial_data
    view.get_result_data = get_result_data
