"""URL configuration for the test suite: admin, sitemap, robots.txt, llms.txt and pages."""

from django.urls import include, path
from wagtail import urls as wagtail_urls
from wagtail.admin import urls as wagtailadmin_urls
from wagtail.contrib.sitemaps.views import sitemap

from wagtail_seo_tools.views import llms_txt, robots_txt

urlpatterns = [
    path("admin/", include(wagtailadmin_urls)),
    path("sitemap.xml", sitemap),
    path("robots.txt", robots_txt),
    path("llms.txt", llms_txt),
    path("", include(wagtail_urls)),
]
