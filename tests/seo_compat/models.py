"""A page model that combines wagtail-seo with wagtail-seo-tools (installed only with wagtail-seo)."""

from wagtailseo.models import SeoMixin

from wagtail_seo_tools.models import RobotsMixin


class SeoRobotsPage(RobotsMixin, SeoMixin):
    promote_panels = SeoMixin.seo_panels + RobotsMixin.robots_panels
