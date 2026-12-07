"""Per-link ``rel`` values for the external links of rich text.

The rich text editor stores nothing but the URL of an external link. The rel values
chosen in the link dialog therefore travel as a marker at the end of that URL, for
example ``https://example.com/#rel=sponsored``. When the rich text is rendered, the
marker leaves the URL and becomes the rel attribute.
"""

import re

from django.utils.html import escape
from wagtail.rich_text import LinkHandler

REL_VALUES = ("sponsored", "ugc", "nofollow")

_VALUE = "|".join(REL_VALUES)
_MARKER = re.compile(rf"#rel=((?:{_VALUE})(?:,(?:{_VALUE}))*)\Z")


def split_rel_marker(url):
    """Split ``url`` into the URL without the marker and the list of rel values."""
    match = _MARKER.search(url)
    if match is None:
        return url, []
    return url[: match.start()], match.group(1).split(",")


def add_rel_marker(url, values):
    """Return ``url`` with a marker for ``values``. A marker it already has is replaced."""
    url, _ = split_rel_marker(url)
    if not values:
        return url
    return f"{url}#rel={','.join(values)}"


class ExternalLinkRelHandler(LinkHandler):
    """Renders the external links of rich text and turns the marker into ``rel``.

    Wagtail calls the handler for the links whose URL starts with http: or https:.
    """

    identifier = "external"

    @staticmethod
    def expand_db_attributes(attrs):
        # Wagtail hands over the values with the entities decoded, all but the apostrophe.
        attrs = {name: value.replace("&#x27;", "'") for name, value in attrs.items()}
        attrs["href"], values = split_rel_marker(attrs.get("href", ""))
        if values:
            attrs["rel"] = " ".join(dict.fromkeys(attrs.get("rel", "").split() + values))
        rendered = "".join(f' {name}="{escape(value)}"' for name, value in attrs.items())
        return f"<a{rendered}>"
