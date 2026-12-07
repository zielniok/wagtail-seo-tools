"""Compatibility with wagtail-seo: both packages on one page model, side by side.

The tests are skipped when wagtail-seo is not installed (``pip install wagtail-seo``).
"""

import re

import pytest
from django.template import Context, Template
from django.test import RequestFactory
from wagtail.admin.panels import get_edit_handler
from wagtail.models import Site

pytest.importorskip("wagtailseo")

from tests.seo_compat.models import SeoRobotsPage  # noqa: E402


@pytest.fixture
def make_page(db):
    def make(slug, **fields):
        root = Site.objects.get(is_default_site=True).root_page
        return root.add_child(instance=SeoRobotsPage(title=slug, slug=slug, **fields))

    return make


def render_head(page):
    """Render the wagtail-seo meta template and the robots tag, like a base template would."""
    template = Template(
        "{% load wagtail_seo_tags %}"
        '{% include "wagtailseo/meta.html" %}'
        "{% robots_meta %}"
    )
    request = RequestFactory().get("/")
    return template.render(Context({"self": page, "page": page, "request": request}))


def test_the_fields_of_both_packages_are_in_the_editor_form():
    form_class = get_edit_handler(SeoRobotsPage).get_form_class()
    for name in ("canonical_url", "og_image", "robots_noindex", "robots_nofollow"):
        assert name in form_class.base_fields


def test_field_names_do_not_overlap():
    seo_fields = {f.name for f in SeoRobotsPage._meta.get_fields()}
    for name in ("canonical_url", "og_image", "robots_noindex", "robots_nofollow"):
        assert name in seo_fields
    # Every field name exists once: Django would refuse a clash when the model is built.
    names = [f.name for f in SeoRobotsPage._meta.get_fields()]
    assert len(names) == len(set(names))


def test_page_saves_with_both_field_sets(make_page):
    page = make_page("both", canonical_url="https://example.com/original/", robots_noindex=True)

    reloaded = SeoRobotsPage.objects.get(pk=page.pk)

    assert reloaded.canonical_url == "https://example.com/original/"
    assert reloaded.robots_directives == ["noindex"]


def test_head_has_canonical_from_wagtail_seo_and_robots_from_this_package(make_page):
    page = make_page("both", canonical_url="https://example.com/original/", robots_noindex=True)

    head = render_head(page)

    assert head.count('<link rel="canonical"') == 1
    assert 'href="https://example.com/original/"' in head
    assert head.count('<meta name="robots"') == 1
    assert '<meta name="robots" content="noindex">' in head


def test_head_has_no_robots_tag_for_an_indexable_page(make_page):
    head = render_head(make_page("indexable"))

    assert '<meta name="robots"' not in head
    assert head.count('<link rel="canonical"') == 1


def test_the_two_packages_set_no_meta_tag_twice(make_page):
    head = render_head(make_page("both", robots_noindex=True, robots_nofollow=True))

    tags = re.findall(r'<meta name="([^"]+)"', head)
    assert len(tags) == len(set(tags))


def test_noindex_page_leaves_the_sitemap(make_page):
    page = make_page("hidden", robots_noindex=True)

    assert page.get_sitemap_urls() == []
