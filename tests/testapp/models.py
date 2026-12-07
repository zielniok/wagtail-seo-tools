"""Page models that exist only for the test suite."""

from wagtail.models import Page

from wagtail_seo_tools.models import RobotsMixin


class RobotsPage(RobotsMixin, Page):
    promote_panels = Page.promote_panels + RobotsMixin.robots_panels
