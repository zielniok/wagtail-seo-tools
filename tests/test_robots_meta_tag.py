"""Tests for the {% robots_meta %} template tag."""

import pytest
from django.template import Context, Template
from wagtail.models import Page

from tests.testapp.models import RobotsPage


def render(template_string, **context):
    template = Template("{% load wagtail_seo_tags %}" + template_string)
    return template.render(Context(context))


@pytest.mark.parametrize(
    ("noindex", "nofollow", "expected"),
    [
        (False, False, ""),
        (True, False, '<meta name="robots" content="noindex">'),
        (False, True, '<meta name="robots" content="nofollow">'),
        (True, True, '<meta name="robots" content="noindex, nofollow">'),
    ],
)
def test_tag_renders_only_the_switched_on_directives(noindex, nofollow, expected):
    page = RobotsPage(robots_noindex=noindex, robots_nofollow=nofollow)
    assert render("{% robots_meta %}", page=page) == expected


def test_tag_renders_nothing_for_a_page_without_the_mixin():
    assert render("{% robots_meta %}", page=Page(title="Plain")) == ""


def test_tag_renders_nothing_without_a_page_in_the_context():
    assert render("{% robots_meta %}") == ""


def test_tag_accepts_an_explicit_page():
    page = RobotsPage(robots_noindex=True)
    assert (
        render("{% robots_meta page=other %}", other=page)
        == '<meta name="robots" content="noindex">'
    )
