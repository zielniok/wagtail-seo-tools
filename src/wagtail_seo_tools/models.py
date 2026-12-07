"""Abstract models that add SEO fields to Wagtail page models."""

from django.db import models
from wagtail.admin.panels import FieldPanel, MultiFieldPanel
from wagtail.contrib.settings.models import BaseSiteSetting, register_setting

# What a site serves as long as an editor has not saved its robots.txt settings.
DEFAULT_ROBOTS_TXT_RULES = "User-agent: *\nDisallow: /admin/"


class RobotsMixin(models.Model):
    """Per-page control of the robots meta tag.

    Add the mixin before ``Page`` in the bases of a page model and append
    ``robots_panels`` to its ``promote_panels``::

        class ContentPage(RobotsMixin, Page):
            promote_panels = Page.promote_panels + RobotsMixin.robots_panels

    The default (both options off) means "index, follow". No tag is needed
    for that, because search engines assume it anyway.

    A page with ``noindex`` also drops out of ``sitemap.xml``. Wagtail's sitemap
    asks every page for its entries, and this mixin answers with none.
    """

    robots_noindex = models.BooleanField(
        default=False,
        verbose_name="noindex",
        help_text="Ask search engines not to show this page in their results.",
    )
    robots_nofollow = models.BooleanField(
        default=False,
        verbose_name="nofollow",
        help_text="Ask search engines not to follow the links on this page.",
    )

    robots_panels = [
        MultiFieldPanel(
            [
                FieldPanel("robots_noindex"),
                FieldPanel("robots_nofollow"),
            ],
            heading="Robots",
        ),
    ]

    class Meta:
        abstract = True

    @property
    def robots_directives(self):
        """The directives that are switched on, e.g. ``["noindex", "nofollow"]``."""
        directives = []
        if self.robots_noindex:
            directives.append("noindex")
        if self.robots_nofollow:
            directives.append("nofollow")
        return directives

    def get_sitemap_urls(self, request=None):
        """Leave the page out of the sitemap when it is set to noindex."""
        if self.robots_noindex:
            return []
        return super().get_sitemap_urls(request)


@register_setting
class RobotsTxtSettings(BaseSiteSetting):
    """The robots.txt of one site, edited under Settings in the Wagtail admin.

    Serve it with the ``robots_txt`` view from ``wagtail_seo_tools.views``.
    """

    rules = models.TextField(
        blank=True,
        default=DEFAULT_ROBOTS_TXT_RULES,
        verbose_name="Rules",
        help_text=(
            "The lines of the file, for example User-agent, Disallow and Allow. "
            "Do not block a page that is set to noindex: crawlers must fetch a "
            "page to see its noindex."
        ),
    )
    include_sitemap = models.BooleanField(
        default=True,
        verbose_name="Add sitemap line",
        help_text="Add a Sitemap line that points to the sitemap.xml of this site.",
    )

    panels = [
        FieldPanel("rules"),
        FieldPanel("include_sitemap"),
    ]

    class Meta:
        verbose_name = "robots.txt"
        verbose_name_plural = "robots.txt"


@register_setting
class LlmsTxtSettings(BaseSiteSetting):
    """The llms.txt of one site, edited under Settings in the Wagtail admin.

    The format is the proposal of https://llmstxt.org/. Serve the file with the
    ``llms_txt`` view from ``wagtail_seo_tools.views``.
    """

    content = models.TextField(
        blank=True,
        verbose_name="Text",
        help_text=(
            "Markdown for the top of the file: a title line that starts with #, a "
            "short summary that starts with >, and notes. Leave empty to use the "
            "title and search description of the start page."
        ),
    )
    include_pages = models.BooleanField(
        default=True,
        verbose_name="Add page list",
        help_text=(
            "Add a link to every page that the sitemap of this site lists. Pages set "
            "to noindex are left out."
        ),
    )

    panels = [
        FieldPanel("content"),
        FieldPanel("include_pages"),
    ]

    class Meta:
        verbose_name = "llms.txt"
        verbose_name_plural = "llms.txt"
