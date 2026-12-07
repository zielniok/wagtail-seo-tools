"""Tests for the link attributes: the marker, the rendering and the link dialog."""

import json
import re

import pytest
from django.template import Context, Template
from wagtail import blocks
from wagtail.admin.rich_text.converters.contentstate import ContentstateConverter
from wagtail.admin.views.chooser import ExternalLinkView
from wagtail.rich_text import RichText, expand_db_html, features

from wagtail_seo_tools.link_dialog import add_rel_checkboxes
from wagtail_seo_tools.links import ExternalLinkRelHandler, add_rel_marker, split_rel_marker

# The marker


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://example.com/#rel=sponsored", ("https://example.com/", ["sponsored"])),
        ("https://example.com/#rel=ugc,nofollow", ("https://example.com/", ["ugc", "nofollow"])),
        ("https://example.com/#top#rel=nofollow", ("https://example.com/#top", ["nofollow"])),
        ("https://example.com/?a=1#rel=ugc", ("https://example.com/?a=1", ["ugc"])),
        ("https://example.com/", ("https://example.com/", [])),
        ("https://example.com/#top", ("https://example.com/#top", [])),
        # Not a marker of this package: left as it is.
        ("https://example.com/#rel=other", ("https://example.com/#rel=other", [])),
        ("https://example.com/#rel=sponsored,other", ("https://example.com/#rel=sponsored,other", [])),
        ("https://example.com/#rel=sponsored/more", ("https://example.com/#rel=sponsored/more", [])),
        ("", ("", [])),
    ],
)
def test_split_rel_marker(url, expected):
    assert split_rel_marker(url) == expected


def test_add_rel_marker_replaces_an_existing_marker():
    url = add_rel_marker("https://example.com/#rel=ugc", ["sponsored", "nofollow"])
    assert url == "https://example.com/#rel=sponsored,nofollow"


def test_add_rel_marker_without_values_gives_the_plain_url():
    assert add_rel_marker("https://example.com/#top#rel=ugc", []) == "https://example.com/#top"


# Rendering


def test_the_handler_is_registered():
    assert features.get_link_types()["external"] is ExternalLinkRelHandler


def test_marker_becomes_the_rel_attribute():
    assert expand_db_html('<a href="https://example.com/#rel=sponsored">x</a>') == (
        '<a href="https://example.com/" rel="sponsored">x</a>'
    )


def test_each_link_gets_its_own_value():
    html = (
        '<a href="https://a.example/#rel=sponsored">a</a> <a href="https://b.example/">b</a> '
        '<a href="http://c.example/#s#rel=ugc,nofollow">c</a>'
    )
    assert expand_db_html(html) == (
        '<a href="https://a.example/" rel="sponsored">a</a> <a href="https://b.example/">b</a> '
        '<a href="http://c.example/#s" rel="ugc nofollow">c</a>'
    )


def test_existing_rel_is_extended_without_repeats():
    html = '<a href="https://example.com/#rel=sponsored,nofollow" rel="noopener nofollow">x</a>'
    assert expand_db_html(html) == (
        '<a href="https://example.com/" rel="noopener nofollow sponsored">x</a>'
    )


@pytest.mark.parametrize(
    "html",
    [
        '<a href="https://example.com/">x</a>',
        # The way the editor stores an apostrophe, an ampersand and a quote.
        '<a href="https://example.com/it&#x27;s?a=1&amp;copy=2&amp;q=&quot;">x</a>',
        '<a href="https://example.com/" title="a &lt; b">x</a>',
        '<a href="/relative/">x</a>',
        '<a href="#anchor">x</a>',
        '<a href="mailto:someone@example.com">x</a>',
        '<a id="top">anchor without href</a>',
    ],
)
def test_links_without_a_marker_stay_as_they_are(html):
    assert expand_db_html(html) == html


def test_richtext_filter_and_rich_text_block_render_the_rel():
    source = '<p><a href="https://example.com/#rel=ugc">x</a></p>'
    expected = '<p><a href="https://example.com/" rel="ugc">x</a></p>'
    filtered = Template("{% load wagtailcore_tags %}{{ text|richtext }}").render(Context({"text": source}))
    assert filtered == expected
    assert expected in blocks.RichTextBlock().render(RichText(source))


def test_the_editor_keeps_the_marker():
    converter = ContentstateConverter(features=["link"])
    html = '<p data-block-key="a"><a href="https://example.com/#top#rel=sponsored">x</a></p>'
    assert converter.to_database_format(converter.from_database_format(html)) == html


# The link dialog

DIALOG = "/admin/choose-external-link/"


def submit(client, url, rel=(), link_text="x"):
    data = {"external-link-chooser-url": url, "external-link-chooser-link_text": link_text}
    if rel:
        data["external-link-chooser-rel"] = list(rel)
    return json.loads(client.post(DIALOG, data).content)


def checked_boxes(html):
    boxes = re.findall(r'<input[^>]*name="external-link-chooser-rel"[^>]*>', html)
    return [re.search(r'value="(\w+)"', box).group(1) for box in boxes if "checked" in box]


@pytest.mark.django_db
def test_dialog_shows_one_checkbox_per_value(admin_client):
    html = json.loads(admin_client.get(DIALOG).content)["html"]
    values = re.findall(r'<input[^>]*name="external-link-chooser-rel"[^>]*value="(\w+)"', html)
    assert values == ["sponsored", "ugc", "nofollow"]
    assert "Link relationship" in html
    assert checked_boxes(html) == []


@pytest.mark.django_db
def test_ticked_boxes_travel_with_the_url(admin_client):
    result = submit(admin_client, "https://example.com/", rel=["sponsored", "nofollow"])["result"]
    assert result["url"] == "https://example.com/#rel=sponsored,nofollow"
    assert result["title"] == "x"


@pytest.mark.django_db
def test_link_text_falls_back_to_the_url_without_marker(admin_client):
    result = submit(admin_client, "https://example.com/", rel=["ugc"], link_text="")["result"]
    assert result["title"] == "https://example.com/"


@pytest.mark.django_db
def test_no_ticked_box_leaves_the_url_alone(admin_client):
    result = submit(admin_client, "https://example.com/#top")["result"]
    assert result["url"] == "https://example.com/#top"


@pytest.mark.django_db
def test_editing_a_link_shows_the_plain_url_and_the_ticks(admin_client):
    response = admin_client.get(DIALOG, {"link_url": "https://example.com/#rel=ugc,nofollow"})
    html = json.loads(response.content)["html"]
    assert 'value="https://example.com/"' in html
    assert "#rel=" not in html.split("<form", 1)[1].split(">", 1)[1]
    assert checked_boxes(html) == ["ugc", "nofollow"]


@pytest.mark.django_db
def test_removing_the_ticks_removes_the_rel(admin_client):
    # The dialog is opened for a marked link and sent back without a tick.
    data = {"external-link-chooser-url": "https://example.com/"}
    response = admin_client.post(DIALOG + "?link_url=https%3A//example.com/%23rel%3Dugc", data)
    assert json.loads(response.content)["result"]["url"] == "https://example.com/"


@pytest.mark.django_db
def test_a_relative_url_cannot_carry_a_rel(admin_client):
    response = submit(admin_client, "/relative/", rel=["sponsored"])
    assert response["step"] == "external_link"
    assert "needs a full URL" in response["html"]


@pytest.mark.django_db
def test_a_relative_url_without_ticks_still_works(admin_client):
    result = submit(admin_client, "/relative/#top")["result"]
    assert result["url"] == "/relative/#top"


def test_extending_the_dialog_twice_changes_nothing():
    form_class = ExternalLinkView.form_class
    add_rel_checkboxes()
    assert ExternalLinkView.form_class is form_class
