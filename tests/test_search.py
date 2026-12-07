"""Tests for the search filter: noindex pages stay out of the site search."""

import pytest
from wagtail.models import Page, Site

from tests.testapp.models import RobotsPage
from wagtail_seo_tools.search import exclude_noindex, noindex_page_ids


@pytest.fixture
def make_page(db, django_capture_on_commit_callbacks):
    """Create a live page below the root page of the default site and index it.

    Wagtail 7.0 updates the search index when the transaction commits. A test runs
    inside a transaction that never commits, so the callbacks are run by hand.
    """

    def make(model, slug, **fields):
        root = Site.objects.get(is_default_site=True).root_page
        with django_capture_on_commit_callbacks(execute=True):
            return root.add_child(instance=model(title=f"Apfel {slug}", slug=slug, **fields))

    return make


def titles(queryset):
    return sorted(page.title for page in queryset)


def test_noindex_page_ids_lists_only_noindex_pages(make_page):
    make_page(RobotsPage, "visible")
    make_page(RobotsPage, "nofollow-only", robots_nofollow=True)
    hidden = make_page(RobotsPage, "hidden", robots_noindex=True)
    assert list(noindex_page_ids()) == [hidden.pk]


def test_noindex_page_is_not_found_by_the_search(make_page):
    make_page(RobotsPage, "visible")
    make_page(RobotsPage, "hidden", robots_noindex=True)

    results = exclude_noindex(Page.objects.live()).search("Apfel")

    assert titles(results) == ["Apfel visible"]


def test_nofollow_alone_stays_in_the_search(make_page):
    make_page(RobotsPage, "nofollow-only", robots_nofollow=True)

    results = exclude_noindex(Page.objects.live()).search("Apfel")

    assert titles(results) == ["Apfel nofollow-only"]


def test_page_without_the_mixin_stays_in_the_search(make_page):
    make_page(Page, "plain")
    make_page(RobotsPage, "hidden", robots_noindex=True)

    results = exclude_noindex(Page.objects.live()).search("Apfel")

    assert titles(results) == ["Apfel plain"]


def test_queryset_without_noindex_pages_is_unchanged(make_page):
    make_page(RobotsPage, "visible")

    assert titles(exclude_noindex(Page.objects.live()).filter(slug="visible")) == [
        "Apfel visible"
    ]
