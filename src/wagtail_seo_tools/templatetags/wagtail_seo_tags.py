"""Template tags of wagtail-seo-tools. Load them with ``{% load wagtail_seo_tags %}``."""

import json

from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from wagtail_seo_tools.headings import add_heading_ids

register = template.Library()


@register.simple_tag(takes_context=True)
def robots_meta(context, page=None):
    """Render the robots meta tag of a page, or nothing.

    Place ``{% robots_meta %}`` in the ``<head>``. The tag reads ``page`` from
    the template context. Pass ``page=...`` to use another page.

    Nothing is rendered when no directive is switched on, or when the page has
    no ``robots_directives`` (a page model without ``RobotsMixin``, or a view
    that has no page).
    """
    if page is None:
        page = context.get("page")
    directives = getattr(page, "robots_directives", None)
    if not directives:
        return ""
    return format_html('<meta name="robots" content="{}">', ", ".join(directives))


# The escapes that json_script() of Django uses, so a title can never close the script tag.
BACKSLASH = chr(92)
_JSON_ESCAPES = {ord(">"): BACKSLASH + "u003E", ord("<"): BACKSLASH + "u003C", ord("&"): BACKSLASH + "u0026"}


def breadcrumb_items(page, request=None):
    """The pages of the breadcrumb trail, from the site root down to ``page``.

    Pages above the site root and pages that are not live are left out.
    Returns an empty list when the page belongs to no site.
    """
    site = page.get_site()
    if site is None:
        return []
    ancestors = page.get_ancestors(inclusive=True).filter(
        depth__gte=site.root_page.depth, live=True
    )
    return [(item.title, item.get_full_url(request)) for item in ancestors]


@register.simple_tag(takes_context=True)
def breadcrumb_json_ld(context, page=None):
    """Render a BreadcrumbList as JSON-LD, or nothing.

    Place ``{% breadcrumb_json_ld %}`` in the ``<head>``. The tag reads ``page``
    from the template context. Pass ``page=...`` to use another page.

    Search engines expect a trail of at least two items, so the start page
    of a site and views without a page render nothing.
    """
    if page is None:
        page = context.get("page")
    if page is None or not hasattr(page, "get_ancestors"):
        return ""
    items = breadcrumb_items(page, context.get("request"))
    if len(items) < 2:
        return ""
    data = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": position, "name": name, "item": url}
            for position, (name, url) in enumerate(items, start=1)
        ],
    }
    payload = json.dumps(data, ensure_ascii=False).translate(_JSON_ESCAPES)
    return format_html('<script type="application/ld+json">{}</script>', mark_safe(payload))


@register.filter(is_safe=True)
def heading_ids(html, option=""):
    """Add an id to every h2, h3 and h4 of ``html`` that has none.

    Use it after ``richtext``: ``{{ page.body|richtext|heading_ids }}``. The id
    is the slug of the heading text, so ``<h2>Support and updates</h2>`` becomes
    ``<h2 id="support-and-updates">`` and a link to ``#support-and-updates`` works.
    A StreamField works too: ``{{ page.body|heading_ids }}``.

    ``{{ page.body|richtext|heading_ids:"anchors" }}`` also puts a link behind
    each heading text. Load ``wagtail_seo_tools/heading-anchors.css`` with it.
    """
    if not html:
        return html
    anchors = option == "anchors"
    if hasattr(html, "__html__"):
        return mark_safe(add_heading_ids(html.__html__(), anchors))
    return add_heading_ids(str(html), anchors)
