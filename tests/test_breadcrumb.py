"""Tests for the BreadcrumbList JSON-LD tag."""

import json
import re

import pytest
from django.template import Context, Template
from wagtail.models import Page, Site

from tests.testapp.models import RobotsPage


def render(template_string, **context):
    return Template("{% load wagtail_seo_tags %}" + template_string).render(Context(context))


def read_json_ld(html):
    match = re.fullmatch(r'<script type="application/ld\+json">(.*)</script>', html, re.DOTALL)
    assert match, html
    return json.loads(match.group(1))


@pytest.fixture
def tree(db):
    """Start page "Home" with the child "Section" and the grandchild "Article"."""
    home = Site.objects.get(is_default_site=True).root_page
    Page.objects.filter(pk=home.pk).update(title="Home")
    home.refresh_from_db()
    section = home.add_child(instance=RobotsPage(title="Section", slug="section"))
    article = section.add_child(instance=RobotsPage(title="Article", slug="article"))
    return home, section, article


def test_nested_page_lists_the_trail_from_the_site_root(tree):
    _, _, article = tree

    data = read_json_ld(render("{% breadcrumb_json_ld %}", page=article))

    assert data["@context"] == "https://schema.org"
    assert data["@type"] == "BreadcrumbList"
    assert data["itemListElement"] == [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": "http://localhost/"},
        {"@type": "ListItem", "position": 2, "name": "Section", "item": "http://localhost/section/"},
        {"@type": "ListItem", "position": 3, "name": "Article", "item": "http://localhost/section/article/"},
    ]


def test_child_of_the_site_root_has_two_items(tree):
    _, section, _ = tree

    data = read_json_ld(render("{% breadcrumb_json_ld %}", page=section))

    assert [item["name"] for item in data["itemListElement"]] == ["Home", "Section"]


def test_site_root_renders_nothing(tree):
    home, _, _ = tree
    assert render("{% breadcrumb_json_ld %}", page=home) == ""


def test_view_without_a_page_renders_nothing(db):
    assert render("{% breadcrumb_json_ld %}") == ""


def test_page_outside_every_site_renders_nothing(db):
    tree_root = Page.get_first_root_node()
    assert render("{% breadcrumb_json_ld %}", page=tree_root) == ""


def test_page_that_is_not_live_is_left_out_of_the_trail(tree):
    _, section, article = tree
    Page.objects.filter(pk=section.pk).update(live=False)

    data = read_json_ld(render("{% breadcrumb_json_ld %}", page=article))

    assert [item["name"] for item in data["itemListElement"]] == ["Home", "Article"]


def test_page_is_read_from_the_context_or_the_argument(tree):
    _, section, article = tree

    from_context = read_json_ld(render("{% breadcrumb_json_ld %}", page=article))
    from_argument = read_json_ld(render("{% breadcrumb_json_ld page=other %}", page=article, other=section))

    assert len(from_context["itemListElement"]) == 3
    assert len(from_argument["itemListElement"]) == 2


def test_a_title_cannot_close_the_script_tag(tree):
    home, _, _ = tree
    nasty = home.add_child(instance=RobotsPage(title="</script><b>& co", slug="nasty"))

    html = render("{% breadcrumb_json_ld %}", page=nasty)

    assert html.count("</script>") == 1
    assert "<b>" not in html
    assert read_json_ld(html)["itemListElement"][1]["name"] == "</script><b>& co"


def test_non_ascii_titles_are_kept_readable(tree):
    home, _, _ = tree
    page = home.add_child(instance=RobotsPage(title="Über uns", slug="ueber-uns"))

    html = render("{% breadcrumb_json_ld %}", page=page)

    assert "Über uns" in html
