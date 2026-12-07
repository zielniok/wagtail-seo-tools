# Changelog

## 0.1.0 (2026-12-07)

First release. It supports Wagtail 7.0 up to 8.1 and Python 3.10 or newer.

- Robots control per page: noindex and nofollow in the page editor, with a matching meta robots tag.
- Sitemap exclusion of noindex pages.
- Search filter that hides noindex pages from the site search.
- robots.txt from site settings.
- llms.txt from site settings, with an automatic page list.
- Breadcrumb structured data as JSON-LD.
- Link attributes `sponsored`, `ugc` and `nofollow` in the External link dialog.
- Heading anchors: ids on h2 to h4, with an optional link icon.
