"""Smoke tests: the package imports and Django loads it as an app."""

from django.apps import apps

import wagtail_seo_tools


def test_version_is_set():
    assert wagtail_seo_tools.__version__


def test_app_is_registered():
    config = apps.get_app_config("wagtail_seo_tools")
    assert config.verbose_name == "Wagtail SEO Tools"
