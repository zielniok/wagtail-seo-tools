"""Tests for the robots.txt of a site: settings, view and multi-site behaviour."""

import pytest
from wagtail.models import Site

from wagtail_seo_tools.models import DEFAULT_ROBOTS_TXT_RULES, RobotsTxtSettings
from wagtail_seo_tools.views import robots_txt_content


@pytest.fixture
def default_site(db):
    return Site.objects.get(is_default_site=True)


def test_defaults_of_the_settings():
    settings = RobotsTxtSettings()
    assert settings.rules == DEFAULT_ROBOTS_TXT_RULES
    assert settings.include_sitemap is True


def test_site_without_saved_settings_gets_default_rules_and_sitemap_line(default_site):
    text = robots_txt_content(default_site)
    assert text == "User-agent: *\nDisallow: /admin/\n\nSitemap: http://localhost/sitemap.xml\n"


def test_content_without_a_site_has_no_sitemap_line():
    assert robots_txt_content(None) == "User-agent: *\nDisallow: /admin/\n"


def test_saved_rules_replace_the_defaults(default_site):
    RobotsTxtSettings.objects.create(
        site=default_site, rules="User-agent: *\nDisallow: /search/\n"
    )
    text = robots_txt_content(default_site)
    assert text.startswith("User-agent: *\nDisallow: /search/\n\nSitemap:")
    assert "/admin/" not in text


def test_sitemap_line_can_be_switched_off(default_site):
    RobotsTxtSettings.objects.create(
        site=default_site, rules="User-agent: *\nAllow: /", include_sitemap=False
    )
    assert robots_txt_content(default_site) == "User-agent: *\nAllow: /\n"


def test_empty_rules_leave_only_the_sitemap_line(default_site):
    RobotsTxtSettings.objects.create(site=default_site, rules="")
    assert robots_txt_content(default_site) == "Sitemap: http://localhost/sitemap.xml\n"


def test_view_serves_plain_text(client, default_site):
    response = client.get("/robots.txt")
    assert response.status_code == 200
    assert response["Content-Type"] == "text/plain; charset=utf-8"
    assert response.content.decode().startswith("User-agent: *")


def test_view_does_not_write_to_the_database(client, default_site):
    client.get("/robots.txt")
    assert RobotsTxtSettings.objects.count() == 0


def test_view_accepts_only_get_and_head(client, default_site):
    assert client.head("/robots.txt").status_code == 200
    assert client.post("/robots.txt").status_code == 405


def test_each_site_serves_its_own_rules_and_hostname(client, default_site):
    other = Site.objects.create(
        hostname="other.example", root_page=default_site.root_page, site_name="Other"
    )
    RobotsTxtSettings.objects.create(site=other, rules="User-agent: *\nDisallow: /")

    response = client.get("/robots.txt", HTTP_HOST="other.example")

    assert response.content.decode() == (
        "User-agent: *\nDisallow: /\n\nSitemap: http://other.example/sitemap.xml\n"
    )
    default_response = client.get("/robots.txt", HTTP_HOST="localhost")
    assert "Disallow: /admin/" in default_response.content.decode()
    assert "http://localhost/sitemap.xml" in default_response.content.decode()
