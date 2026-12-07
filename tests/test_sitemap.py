"""Tests for the sitemap exclusion of RobotsMixin."""

import pytest
from wagtail.models import Site

from tests.testapp.models import RobotsPage


def make_page(slug, **fields):
    """Create a live page below the root page of the default site."""
    root = Site.objects.get(is_default_site=True).root_page
    return root.add_child(instance=RobotsPage(title=slug, slug=slug, **fields))


@pytest.mark.django_db
def test_page_without_noindex_is_listed():
    page = make_page("visible")
    entries = page.get_sitemap_urls()
    assert len(entries) == 1
    assert entries[0]["location"].endswith("/visible/")


@pytest.mark.django_db
def test_noindex_page_has_no_entries():
    page = make_page("hidden", robots_noindex=True)
    assert page.get_sitemap_urls() == []


@pytest.mark.django_db
def test_nofollow_alone_keeps_the_page_listed():
    page = make_page("nofollow-only", robots_nofollow=True)
    assert len(page.get_sitemap_urls()) == 1


@pytest.mark.django_db
def test_sitemap_xml_lists_only_pages_without_noindex(client):
    make_page("visible")
    make_page("hidden", robots_noindex=True)
    make_page("nofollow-only", robots_nofollow=True)

    response = client.get("/sitemap.xml")

    assert response.status_code == 200
    body = response.content.decode()
    assert "/visible/" in body
    assert "/nofollow-only/" in body
    assert "/hidden/" not in body
