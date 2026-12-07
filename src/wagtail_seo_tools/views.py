"""Views of wagtail-seo-tools."""

from django.http import Http404, HttpResponse
from django.views.decorators.http import require_safe
from wagtail.contrib.sitemaps import Sitemap
from wagtail.models import Site

from wagtail_seo_tools.models import (
    DEFAULT_ROBOTS_TXT_RULES,
    LlmsTxtSettings,
    RobotsTxtSettings,
)


def robots_txt_content(site):
    """The text of the robots.txt of a site.

    A site without saved settings gets the default rules and a sitemap line.
    Without any site (no match and no default site) only the default rules
    are returned, because the sitemap line needs the address of the site.
    """
    if site is None:
        return DEFAULT_ROBOTS_TXT_RULES + "\n"

    # Read without creating the settings row, because a robots.txt request must not write.
    settings = RobotsTxtSettings.objects.filter(site=site).first() or RobotsTxtSettings(site=site)

    blocks = []
    rules = settings.rules.strip()
    if rules:
        blocks.append(rules)
    if settings.include_sitemap:
        blocks.append(f"Sitemap: {site.root_url}/sitemap.xml")
    return "\n\n".join(blocks) + "\n"


@require_safe
def robots_txt(request):
    """Serve the robots.txt of the site that matches the request."""
    site = Site.find_for_request(request)
    return HttpResponse(robots_txt_content(site), content_type="text/plain; charset=utf-8")


class _SiteSitemap(Sitemap):
    """The Wagtail sitemap of a given site, used to pick the pages of llms.txt."""

    def __init__(self, site, request=None):
        super().__init__(request)
        self.site = site

    def get_wagtail_site(self):
        return self.site


def _one_line(text):
    """``text`` without line breaks and repeated spaces."""
    return " ".join(text.split())


def _page_links(site, request=None):
    """A Markdown list item for every address that the sitemap of ``site`` lists.

    Each page answers through ``get_sitemap_urls``, so a page that keeps itself
    out of the sitemap (such as a noindex page) is not listed here either.
    """
    lines = []
    for page in _SiteSitemap(site, request).items():
        for entry in page.get_sitemap_urls(request):
            title = _one_line(page.title).replace("[", "\\[").replace("]", "\\]")
            line = f"- [{title}]({entry['location']})"
            description = _one_line(page.search_description)
            if description:
                line += f": {description}"
            lines.append(line)
    return lines


def llms_txt_content(site, request=None):
    """The text of the llms.txt of a site.

    The head is the text of the editor. An empty text is replaced by the name of
    the site (or the title of its start page) and the search description of the
    start page. The file always starts with a title line, because the format
    requires one. The page list follows under "## Pages".
    """
    # Read without creating the settings row, because a request must not write.
    settings = LlmsTxtSettings.objects.filter(site=site).first() or LlmsTxtSettings(site=site)

    title = f"# {_one_line(site.site_name or site.root_page.title)}"
    # A textarea sends Windows line endings.
    text = "\n".join(settings.content.strip().splitlines())
    if not text:
        blocks = [title]
        summary = _one_line(site.root_page.search_description)
        if summary:
            blocks.append(f"> {summary}")
    elif text.startswith("# "):
        blocks = [text]
    else:
        blocks = [title, text]

    if settings.include_pages:
        links = _page_links(site, request)
        if links:
            blocks.append("## Pages\n\n" + "\n".join(links))
    return "\n\n".join(blocks) + "\n"


@require_safe
def llms_txt(request):
    """Serve the llms.txt of the site that matches the request."""
    site = Site.find_for_request(request)
    if site is None:
        raise Http404("No site matches this request.")
    return HttpResponse(llms_txt_content(site, request), content_type="text/plain; charset=utf-8")
