"""Tests for the heading ids: h2 to h4 get an id that anchor links can use."""

import pytest
from django.contrib.staticfiles import finders
from django.template import Context, Template
from django.utils.safestring import mark_safe

from wagtail_seo_tools.headings import add_heading_ids


@pytest.mark.parametrize("tag", ["h2", "h3", "h4"])
def test_heading_gets_the_slug_of_its_text_as_id(tag):
    html = f"<{tag}>Support and updates</{tag}>"
    assert add_heading_ids(html) == f'<{tag} id="support-and-updates">Support and updates</{tag}>'


@pytest.mark.parametrize("tag", ["h1", "h5", "h6"])
def test_other_heading_levels_stay_as_they_are(tag):
    html = f"<{tag}>Title</{tag}>"
    assert add_heading_ids(html) == html


def test_html_without_headings_stays_as_it_is():
    html = "<p>Text with an <a href=\"#top\">anchor</a>.</p>"
    assert add_heading_ids(html) == html


def test_existing_id_is_kept():
    html = '<h2 id="own">Support</h2>'
    assert add_heading_ids(html) == html


def test_existing_id_among_other_attributes_is_kept():
    html = '<h2 class="lead" id="own" data-x="1">Support</h2>'
    assert add_heading_ids(html) == html


def test_data_id_is_not_taken_for_an_id():
    result = add_heading_ids('<h2 data-id="7">Support</h2>')
    assert result == '<h2 id="support" data-id="7">Support</h2>'


def test_other_attributes_are_kept():
    result = add_heading_ids('<h2 class="lead" data-block-key="abc12">Support</h2>')
    assert result == '<h2 id="support" class="lead" data-block-key="abc12">Support</h2>'


def test_tag_case_is_kept():
    assert add_heading_ids("<H2>Support</H2>") == '<H2 id="support">Support</H2>'


def test_a_closing_tag_with_a_space_is_kept():
    assert add_heading_ids("<h2>Support</h2 >") == '<h2 id="support">Support</h2 >'


def test_tags_inside_the_heading_are_not_part_of_the_id():
    result = add_heading_ids('<h2><em>Tips</em> and <a href="/x/">tricks</a></h2>')
    assert result.startswith('<h2 id="tips-and-tricks">')


def test_entities_are_resolved_before_the_slug_is_built():
    assert add_heading_ids("<h2>Terms &amp; conditions</h2>").startswith('<h2 id="terms-conditions">')


def test_umlauts_and_sharp_s_stay_in_the_id():
    result = add_heading_ids("<h2>Größe und Maße</h2>")
    assert result.startswith('<h2 id="größe-und-maße">')


def test_a_heading_across_several_lines_gets_an_id():
    result = add_heading_ids("<h2>\n  Support\n  and updates\n</h2>")
    assert result.startswith('<h2 id="support-and-updates">')


def test_a_heading_without_letters_or_digits_gets_no_id():
    html = "<h2>&hellip; ?!</h2>"
    assert add_heading_ids(html) == html


def test_an_empty_heading_gets_no_id():
    assert add_heading_ids("<h2></h2>") == "<h2></h2>"


def test_repeated_texts_get_a_number():
    result = add_heading_ids("<h2>FAQ</h2><h3>FAQ</h3><h2>FAQ</h2>")
    assert result == (
        '<h2 id="faq">FAQ</h2><h3 id="faq-2">FAQ</h3><h2 id="faq-3">FAQ</h2>'
    )


def test_an_id_that_exists_elsewhere_in_the_html_is_not_reused():
    result = add_heading_ids('<div id="faq"></div><h2>FAQ</h2>')
    assert result == '<div id="faq"></div><h2 id="faq-2">FAQ</h2>'


def test_an_id_of_a_later_heading_is_not_reused():
    result = add_heading_ids('<h2>FAQ</h2><h2 id="faq">Own</h2>')
    assert result == '<h2 id="faq-2">FAQ</h2><h2 id="faq">Own</h2>'


def test_running_the_function_twice_changes_nothing():
    once = add_heading_ids("<h2>FAQ</h2><h2>FAQ</h2><h3>Support</h3>")
    assert add_heading_ids(once) == once


def test_a_heading_inside_a_block_keeps_its_surroundings():
    html = '<div class="rich-text"><p>Intro</p><h2>Support</h2><p>Text</p></div>'
    assert add_heading_ids(html) == (
        '<div class="rich-text"><p>Intro</p><h2 id="support">Support</h2><p>Text</p></div>'
    )


def render(html):
    template = Template("{% load wagtail_seo_tags %}{{ html|heading_ids }}")
    return template.render(Context({"html": html}))


def test_filter_adds_ids_and_does_not_escape_safe_html():
    result = render(mark_safe("<h2>Support</h2><p>Text</p>"))
    assert result == '<h2 id="support">Support</h2><p>Text</p>'


class RenderedBlocks:
    """Stands in for a StreamField value: it renders itself through __html__."""

    def __init__(self, html):
        self.html = html

    def __html__(self):
        return self.html


def test_filter_accepts_a_rendered_stream_value_and_keeps_it_safe():
    blocks = RenderedBlocks('<div class="block-text"><h2>Support</h2></div>')
    assert render(blocks) == '<div class="block-text"><h2 id="support">Support</h2></div>'


def test_filter_escapes_a_plain_string():
    assert render("<h2>Support</h2>") == "&lt;h2 id=&quot;support&quot;&gt;Support&lt;/h2&gt;"


@pytest.mark.django_db
def test_filter_works_on_the_output_of_richtext():
    template = Template("{% load wagtailcore_tags wagtail_seo_tags %}{{ text|richtext|heading_ids }}")
    text = '<h2>Links</h2><p><a href="https://example.com/#rel=ugc">x</a></p>'
    result = template.render(Context({"text": text}))
    assert result == '<h2 id="links">Links</h2><p><a href="https://example.com/" rel="ugc">x</a></p>'


def test_filter_leaves_an_empty_value_alone():
    assert render("") == ""


def link(identifier):
    return f'<a class="heading-anchor" href="#{identifier}" aria-label="Link to this section"></a>'


@pytest.mark.parametrize("tag", ["h2", "h3", "h4"])
def test_anchor_is_added_behind_the_heading_text(tag):
    result = add_heading_ids(f"<{tag}>Support</{tag}>", anchors=True)
    assert result == f'<{tag} id="support">Support{link("support")}</{tag}>'


def test_anchors_point_to_the_numbered_ids():
    result = add_heading_ids("<h2>FAQ</h2><h2>FAQ</h2>", anchors=True)
    assert result == f'<h2 id="faq">FAQ{link("faq")}</h2><h2 id="faq-2">FAQ{link("faq-2")}</h2>'


def test_anchor_points_to_an_existing_id():
    result = add_heading_ids('<h2 id="own">Support</h2>', anchors=True)
    assert result == f'<h2 id="own">Support{link("own")}</h2>'


def test_the_id_in_the_anchor_is_escaped():
    result = add_heading_ids("""<h2 id='a"b'>Support</h2>""", anchors=True)
    assert 'href="#a&quot;b"' in result


@pytest.mark.parametrize(
    "html",
    [
        "<h1>Title</h1>",
        "<h2></h2>",
        "<h2>?!</h2>",
        '<h2 id="own"></h2>',
        '<h2 id="">Support</h2>',
    ],
)
def test_no_anchor_without_text_or_id(html):
    assert add_heading_ids(html, anchors=True) == html


def test_a_second_run_adds_no_second_anchor():
    once = add_heading_ids("<h2>FAQ</h2><h2>FAQ</h2>", anchors=True)
    assert add_heading_ids(once, anchors=True) == once


def test_anchors_can_be_added_after_the_ids():
    ids_only = add_heading_ids("<h2>Support</h2>")
    assert add_heading_ids(ids_only, anchors=True) == add_heading_ids("<h2>Support</h2>", anchors=True)


def render_with(option, html):
    template = Template('{% load wagtail_seo_tags %}{{ html|heading_ids:"' + option + '" }}')
    return template.render(Context({"html": html}))


def test_filter_adds_anchors_on_request():
    result = render_with("anchors", mark_safe("<h2>Support</h2>"))
    assert result == f'<h2 id="support">Support{link("support")}</h2>'


def test_filter_adds_anchors_to_a_rendered_stream_value():
    result = render_with("anchors", RenderedBlocks("<h2>Support</h2>"))
    assert result == f'<h2 id="support">Support{link("support")}</h2>'


def test_filter_ignores_an_unknown_option():
    assert render_with("anchor", mark_safe("<h2>Support</h2>")) == '<h2 id="support">Support</h2>'


def test_filter_with_anchors_escapes_a_plain_string():
    result = render_with("anchors", "<h2>Support</h2>")
    assert "<" not in result


def test_the_stylesheet_is_a_static_file_of_the_app():
    assert finders.find("wagtail_seo_tools/heading-anchors.css")
