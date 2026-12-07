"""Add id attributes to the headings of an HTML fragment, so that links can point to them.

On request each heading also gets a link to itself, which readers use to copy
the address of a section.
"""

import re
from html import unescape

from django.utils.html import escape, strip_tags
from django.utils.text import slugify
from django.utils.translation import gettext

# A heading from h2 to h4: tag name, the attributes of the start tag, and the inner html.
# Quoted attribute values may contain ">".
_HEADING = re.compile(
    r"""<(h[2-4])\b((?:"[^"]*"|'[^']*'|[^'">])*)>(.*?)</\1\s*>""",
    re.IGNORECASE | re.DOTALL,
)
# An id attribute. "data-id" and similar names do not count.
_ID = re.compile(
    r"""(?<![\w-])id\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))""",
    re.IGNORECASE,
)


# Marks the link that a heading carries, so that a second run does not add another one.
_ANCHOR_MARK = 'class="heading-anchor"'


def _id_value(match):
    """The value of an id attribute found by ``_ID``."""
    return unescape(next(group for group in match.groups() if group is not None))


def _existing_ids(html):
    """The values of all id attributes in ``html``."""
    return {_id_value(match) for match in _ID.finditer(html)}


def _anchor(identifier):
    """An empty link to ``identifier``. The stylesheet of the package draws the icon."""
    label = gettext("Link to this section")
    return f'<a {_ANCHOR_MARK} href="#{escape(identifier)}" aria-label="{escape(label)}"></a>'


def add_heading_ids(html, anchors=False):
    """Return ``html`` with an id on every h2, h3 and h4 that has none.

    The id is the slug of the heading text. Umlauts and other letters stay,
    so "Größe" becomes "größe". A slug that is already taken gets a number
    ("faq", "faq-2", "faq-3"). The ids that ``html`` already contains count
    as taken, and a heading that has an id keeps it. A heading whose text
    has no letters or digits gets no id.

    With ``anchors=True`` every h2, h3 and h4 that has text and an id also
    gets an empty link to itself behind the text.
    """
    used = _existing_ids(html)

    def unused(base):
        candidate, number = base, 1
        while candidate in used:
            number += 1
            candidate = f"{base}-{number}"
        used.add(candidate)
        return candidate

    def rewrite(match):
        heading = match.group(0)
        tag, attrs, inner = match.groups()
        text_slug = slugify(unescape(strip_tags(inner)), allow_unicode=True)
        own = _ID.search(attrs)
        if own:
            identifier = _id_value(own)
        elif text_slug:
            identifier = unused(text_slug)
            heading = f'<{tag} id="{identifier}"{heading[len(tag) + 1:]}'
        else:
            return heading
        if anchors and identifier and text_slug and _ANCHOR_MARK not in inner:
            end = heading.rfind("</")
            heading = f"{heading[:end]}{_anchor(identifier)}{heading[end:]}"
        return heading

    return _HEADING.sub(rewrite, html)
