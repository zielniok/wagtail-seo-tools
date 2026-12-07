"""Tests for the llms.txt of a site: settings, page list and view."""

import pytest
from wagtail.models import PageViewRestriction, Site

from tests.testapp.models import RobotsPage
from wagtail_seo_tools.models import LlmsTxtSettings
from wagtail_seo_tools.views import llms_txt_content


@pytest.fixture
def default_site(db):
    site = Site.objects.get(is_default_site=True)
    site.root_page.title = "Start"
    site.root_page.search_description = "What the site is about."
    site.root_page.save()
    return site


def add_page(site, title, slug, **fields):
    """Create a live page below the root page of ``site``."""
    return site.root_page.add_child(instance=RobotsPage(title=title, slug=slug, **fields))


def save_settings(site, **fields):
    return LlmsTxtSettings.objects.create(site=site, **fields)


def test_defaults_of_the_settings():
    settings = LlmsTxtSettings()
    assert settings.content == ""
    assert settings.include_pages is True


def test_empty_text_gives_the_title_and_description_of_the_start_page(default_site):
    save_settings(default_site, include_pages=False)
    assert llms_txt_content(default_site) == "# Start\n\n> What the site is about.\n"


def test_the_site_name_wins_over_the_title_of_the_start_page(default_site):
    default_site.site_name = "Example Site"
    save_settings(default_site, include_pages=False)
    assert llms_txt_content(default_site).startswith("# Example Site\n")


def test_a_start_page_without_description_gives_only_the_title(default_site):
    default_site.root_page.search_description = ""
    save_settings(default_site, include_pages=False)
    assert llms_txt_content(default_site) == "# Start\n"


def test_own_text_replaces_the_generated_head(default_site):
    save_settings(default_site, content="# Mine\n\n> Short.\n", include_pages=False)
    assert llms_txt_content(default_site) == "# Mine\n\n> Short.\n"


def test_text_without_a_title_line_gets_one(default_site):
    save_settings(default_site, content="Only notes.", include_pages=False)
    assert llms_txt_content(default_site) == "# Start\n\nOnly notes.\n"


def test_windows_line_endings_are_normalised(default_site):
    save_settings(default_site, content="# Mine\r\n\r\n> Short.\r\n", include_pages=False)
    assert "\r" not in llms_txt_content(default_site)


def test_page_list_has_title_address_and_description(default_site):
    add_page(default_site, "Prices", "prices", search_description="What it costs.")
    add_page(default_site, "Contact", "contact")

    text = llms_txt_content(default_site)

    assert "\n\n## Pages\n\n- [Start](http://localhost/): What the site is about.\n" in text
    assert "- [Prices](http://localhost/prices/): What it costs.\n" in text
    assert text.endswith("- [Contact](http://localhost/contact/)\n")


def test_noindex_pages_are_left_out(default_site):
    add_page(default_site, "Hidden", "hidden", robots_noindex=True)
    add_page(default_site, "Nofollow", "nofollow", robots_nofollow=True)

    text = llms_txt_content(default_site)

    assert "/hidden/" not in text
    assert "/nofollow/" in text


def test_unpublished_and_private_pages_are_left_out(default_site):
    add_page(default_site, "Draft", "draft", live=False)
    private = add_page(default_site, "Private", "private")
    PageViewRestriction.objects.create(page=private, restriction_type=PageViewRestriction.LOGIN)

    text = llms_txt_content(default_site)

    assert "/draft/" not in text
    assert "/private/" not in text


def test_markdown_in_titles_and_line_breaks_cannot_break_the_list(default_site):
    add_page(default_site, "Guide [new]", "guide", search_description="Line one.\r\nLine two.")
    assert "- [Guide \\[new\\]](http://localhost/guide/): Line one. Line two.\n" in llms_txt_content(
        default_site
    )


def test_page_list_can_be_switched_off(default_site):
    add_page(default_site, "Prices", "prices")
    save_settings(default_site, include_pages=False)
    assert "## Pages" not in llms_txt_content(default_site)


def test_view_serves_plain_text(client, default_site):
    response = client.get("/llms.txt")
    assert response.status_code == 200
    assert response["Content-Type"] == "text/plain; charset=utf-8"
    assert response.content.decode().startswith("# Start\n")


def test_view_does_not_write_to_the_database(client, default_site):
    client.get("/llms.txt")
    assert LlmsTxtSettings.objects.count() == 0


def test_view_accepts_only_get_and_head(client, default_site):
    assert client.head("/llms.txt").status_code == 200
    assert client.post("/llms.txt").status_code == 405


def test_each_site_lists_its_own_pages(client, default_site):
    shop = add_page(default_site, "Shop", "shop")
    shop.add_child(instance=RobotsPage(title="Offer", slug="offer"))
    Site.objects.create(hostname="shop.example", root_page=shop, site_name="Shop")

    text = client.get("/llms.txt", HTTP_HOST="shop.example").content.decode()

    assert text.startswith("# Shop\n")
    assert "- [Offer](http://shop.example/offer/)" in text
    assert "[Start]" not in text


def test_without_any_site_the_view_answers_not_found(client, db):
    Site.objects.all().delete()
    assert client.get("/llms.txt").status_code == 404
