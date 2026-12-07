"""Tests for RobotsMixin: fields, directives and the editor panels."""

import pytest
from wagtail.admin.panels import get_edit_handler
from wagtail.models import Page

from tests.testapp.models import RobotsPage


def test_defaults_switch_nothing_on():
    page = RobotsPage()
    assert page.robots_noindex is False
    assert page.robots_nofollow is False
    assert page.robots_directives == []


@pytest.mark.parametrize(
    ("noindex", "nofollow", "expected"),
    [
        (True, False, ["noindex"]),
        (False, True, ["nofollow"]),
        (True, True, ["noindex", "nofollow"]),
    ],
)
def test_directives_list_what_is_switched_on(noindex, nofollow, expected):
    page = RobotsPage(robots_noindex=noindex, robots_nofollow=nofollow)
    assert page.robots_directives == expected


@pytest.mark.django_db
def test_values_survive_a_database_round_trip():
    root = Page.get_first_root_node()
    page = root.add_child(
        instance=RobotsPage(title="Hidden", slug="hidden", robots_noindex=True)
    )
    reloaded = RobotsPage.objects.get(pk=page.pk)
    assert reloaded.robots_directives == ["noindex"]


def test_editor_form_contains_the_robots_fields():
    form_class = get_edit_handler(RobotsPage).get_form_class()
    assert "robots_noindex" in form_class.base_fields
    assert "robots_nofollow" in form_class.base_fields
