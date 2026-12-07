# wagtail-seo-tools

SEO tools for Wagtail: per-page robots control, sitemap and search filtering, robots.txt, llms.txt, breadcrumb structured data, link attributes and heading anchors.

**Live demo: [ubertext.de](https://ubertext.de)** shows each feature on its own page.

<a href="https://ubertext.de"><img src="https://raw.githubusercontent.com/zielniok/wagtail-seo-tools/main/docs/demo-page.webp" alt="Start page of the demo site ubertext.de" width="600"></a>

> **Status: alpha.** All features below are built and tested. The [changelog](https://github.com/zielniok/wagtail-seo-tools/blob/main/CHANGELOG.md) lists what each release contains.

## Features

- **Robots control per page.** Editors set noindex and nofollow in the page editor. The page renders a matching meta robots tag.
- **Sitemap exclusion.** Pages set to noindex leave `sitemap.xml` without a hand-maintained list of page models.
- **Search filter.** Pages set to noindex are hidden from the site search.
- **robots.txt from site settings.** Editors maintain the file per site in the Wagtail admin.
- **llms.txt from site settings.** Editors write the head of the file per site. The list of pages builds itself and leaves out noindex pages.
- **Breadcrumb structured data.** A `BreadcrumbList` in JSON-LD, generated from the page tree.
- **Link attributes.** Editors tick `sponsored`, `ugc` or `nofollow` for single links in the External link dialog of the rich text editor.
- **Heading anchors.** A template filter gives the headings of a rich text an id taken from their text, so links with a `#fragment` can jump to a section. On request each heading also gets a link icon that readers use to copy its address.

## What this package does not duplicate

Wagtail 8.1 shows the meta title and description with their lengths in the content checks and adds alternate links to multilingual sitemaps. wagtail-seo-tools leaves both to Wagtail.

## Works alongside wagtail-seo

[wagtail-seo](https://github.com/coderedcorp/wagtail-seo) covers meta tags, canonical URLs, Open Graph, Twitter Cards and Organization and Article structured data. wagtail-seo-tools leaves all of that to it.

The two packages are designed to run side by side. wagtail-seo-tools does not depend on wagtail-seo, and its field names carry the prefix `robots_`, so they do not overlap with the fields of wagtail-seo.

A test page model combines `RobotsMixin` with `SeoMixin` of wagtail-seo 3.2.0. The test checks that both field sets appear in the editor, that the page saves, that the head contains one canonical link from wagtail-seo and one robots tag from this package, and that a noindex page leaves the sitemap.

## Compatibility

- Python 3.10 or newer
- Wagtail 7.0 up to 8.1

The test suite (148 tests) passes in three environments:

| Wagtail | Django | Python |
| --- | --- | --- |
| 7.0 | 5.1 | 3.10 |
| 7.3 | 5.2 | 3.10 |
| 8.1 | 6.1 | 3.13 |

Wagtail 8.0 and the versions between the tested ones are not tested.

## Installation

```
pip install wagtail-seo-tools
```

Then add `"wagtail_seo_tools"` to `INSTALLED_APPS` in your Wagtail settings and run `python manage.py migrate`. The package has migrations for the robots.txt and llms.txt settings.

## Usage

### Robots control and sitemap exclusion

Both features come from `RobotsMixin`.

1. Add the mixin before `Page` in the bases of a page model and append its panels to `promote_panels`:

   ```python
   from wagtail.models import Page
   from wagtail_seo_tools.models import RobotsMixin

   class ContentPage(RobotsMixin, Page):
       promote_panels = Page.promote_panels + RobotsMixin.robots_panels
   ```

2. Create and apply the migration with `makemigrations` and `migrate`.

3. Render the meta tag in the `<head>` of your base template:

   ```django
   {% load wagtail_seo_tags %}
   ...
   {% robots_meta %}
   ```

4. Serve the sitemap. Add `"django.contrib.sitemaps"` to `INSTALLED_APPS` and put the route before the Wagtail catch-all in `urls.py`:

   ```python
   from wagtail.contrib.sitemaps.views import sitemap

   urlpatterns = [
       ...
       path("sitemap.xml", sitemap),
       path("", include(wagtail_urls)),
   ]
   ```

Editors then find the checkboxes noindex and nofollow in the Promote tab of the page.

<img src="https://raw.githubusercontent.com/zielniok/wagtail-seo-tools/main/docs/editor-robots-checkboxes.webp" alt="Promote tab with the checkboxes Noindex and Nofollow" width="600">

| Setting | Meta tag | `sitemap.xml` |
| --- | --- | --- |
| neither | none | listed |
| noindex | `<meta name="robots" content="noindex">` | left out |
| nofollow | `<meta name="robots" content="nofollow">` | listed |
| both | `<meta name="robots" content="noindex, nofollow">` | left out |

The sitemap needs no list of page models. Each page that uses the mixin answers for itself.

Limits:

- Only the page itself leaves the sitemap. Its child pages stay listed unless they are set to noindex too.
- A page model without the mixin has no noindex setting and stays listed.
- Multilingual sites are not covered yet. Wagtail lists translations as alternate links inside the sitemap entry of each sibling page, so a noindex translation may still appear there.

### Search filter

The search filter keeps noindex pages out of the site search of your front end. It reads the same `robots_noindex` field as the other two features, so `RobotsMixin` must be on your page models.

Wrap the page queryset of your search view in `exclude_noindex` before you call `search()`:

```python
from wagtail.models import Page
from wagtail_seo_tools.search import exclude_noindex

results = exclude_noindex(Page.objects.live()).search(query)
```

The function finds the page models that use the mixin on its own, so no list of models is needed.

Limits:

- The package does not replace your search view. You make the change in your own view.
- The Wagtail admin search is not affected, so editors still find noindex pages.
- Every search costs one extra query per page model that uses the mixin. Each query reads only the ids of the noindex pages.
- Page models without the mixin stay in the results.
- The filter is tested with the Wagtail database search backend on SQLite. Other backends are not tested yet.

### robots.txt from site settings

The robots.txt of each site is a site setting that editors maintain in the Wagtail admin.

1. Add `"wagtail.contrib.settings"` to `INSTALLED_APPS` and run `migrate`.

2. Put the view before the Wagtail catch-all in `urls.py`:

   ```python
   from wagtail_seo_tools.views import robots_txt

   urlpatterns = [
       ...
       path("robots.txt", robots_txt),
       path("", include(wagtail_urls)),
   ]
   ```

3. Editors open Settings and robots.txt. The setting has two fields: the rules (the lines of the file) and a switch for the Sitemap line.

<img src="https://raw.githubusercontent.com/zielniok/wagtail-seo-tools/main/docs/settings-robots-txt.webp" alt="robots.txt setting in the Wagtail admin with the rules and the sitemap switch" width="600">

A site that has no saved setting serves `User-agent: *` and `Disallow: /admin/` plus the Sitemap line. The Sitemap line is `Sitemap: <root url of the site>/sitemap.xml`, so every site names its own hostname.

Limits:

- The Sitemap line always points to `/sitemap.xml`.
- Do not block a page with `Disallow` when it is set to noindex. Crawlers must fetch the page to see its noindex.
- The view reads the setting and never writes to the database.

### llms.txt from site settings

[llms.txt](https://llmstxt.org/) is a proposal for a Markdown file that tells AI tools what a site is about and which pages it has. Lighthouse checks for the file in its [Agentic Browsing audits](https://developer.chrome.com/docs/lighthouse/agentic-browsing/llms-txt). Google says that [Google Search ignores it](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide), so expect no effect on rankings there.

1. Add `"wagtail.contrib.settings"` to `INSTALLED_APPS` and run `migrate`.

2. Put the view before the Wagtail catch-all in `urls.py`:

   ```python
   from wagtail_seo_tools.views import llms_txt

   urlpatterns = [
       ...
       path("llms.txt", llms_txt),
       path("", include(wagtail_urls)),
   ]
   ```

3. Editors open Settings and llms.txt. The setting has two fields: the text for the top of the file and a switch for the page list.

<img src="https://raw.githubusercontent.com/zielniok/wagtail-seo-tools/main/docs/settings-llms-txt.webp" alt="llms.txt setting in the Wagtail admin with the text and the page list switch" width="600">

A site without a saved setting serves its name (or the title of its start page), the search description of the start page and the page list:

```markdown
# Example Site

> What the site is about.

## Pages

- [Example Site](https://example.com/): What the site is about.
- [Prices](https://example.com/prices/): What it costs.
```

An own text replaces the first two blocks. The package adds the title line when the text does not start with one, because the format requires it.

The page list holds the pages of the sitemap, each with its title and search description. A page leaves the list when it leaves the sitemap, for example because it is set to noindex. The package does not need the sitemap route for this.

Limits:

- The list is flat. It has no sections per part of the site and no per-page switch of its own.
- The file lists the pages. It does not offer Markdown versions of them and there is no `llms-full.txt`.
- Large sites get a long file. Switch the page list off and link the important pages in the text instead.
- The view reads the setting and never writes to the database.

### Breadcrumb structured data

Render a `BreadcrumbList` as JSON-LD in the `<head>` of your base template:

```django
{% load wagtail_seo_tags %}
...
{% breadcrumb_json_ld %}
```

The trail runs from the root page of the site down to the current page. Every item has a name (the page title) and the absolute URL. The tag reads `page` from the template context. Pass `page=...` to use another page.

Limits:

- The tag renders nothing for the start page of a site and for views without a page, because a trail needs at least two items.
- Pages that are not live are left out of the trail.
- The trail does not check view restrictions.
- The names are the page titles. A different breadcrumb label per page is not supported.

### Link attributes

Editors set `sponsored`, `ugc` and `nofollow` for single links. The External link dialog of the rich text editor shows a checkbox for each value. Installing the app is all it takes: no mixin, no migration and no template filter.

<img src="https://raw.githubusercontent.com/zielniok/wagtail-seo-tools/main/docs/editor-link-relationship.webp" alt="External link dialog with the checkboxes Sponsored, User generated content and Nofollow" width="600">

The editor keeps nothing but the URL of a link, so the choice is stored as a marker at the end of that URL, for example `https://example.com/#rel=sponsored`. When the rich text is rendered (the `richtext` filter or a `RichTextBlock`), the marker leaves the URL and becomes the attribute:

```html
<a href="https://example.com/" rel="sponsored">
```

Opening the link again shows the plain URL with the boxes ticked. A URL with a fragment of its own keeps that fragment.

Limits:

- Only full URLs that start with `http:` or `https:` can carry a value. Relative URLs, internal page links, email, phone and anchor links cannot.
- The marker stays visible where the stored text is read without rendering, for example in an API that returns the database format. It can also appear in the link popup of the editor.
- Wagtail has no hook for the form of this dialog. The package extends the `ExternalLinkView` class of Wagtail, so a Wagtail release can break it. The tests cover the dialog.
- The package registers the rich text handler for links of the type `external`. Only one handler per type can be active, so a project with its own handler for that type conflicts with this feature.

### Heading anchors

The rich text editor writes headings without an id, so a link such as `#support-and-updates` has nothing to jump to. The filter `heading_ids` adds an id to every h2, h3 and h4 that has none. Apply it after `richtext`:

```django
{% load wagtailcore_tags wagtail_seo_tags %}
{{ page.body|richtext|heading_ids }}
```

For a StreamField, apply the filter to the whole field: `{{ page.body|heading_ids }}`.

The id is the slug of the heading text, so `<h2>Support and updates</h2>` becomes `<h2 id="support-and-updates">`. A link to `#support-and-updates` then jumps to the heading.

- Letters stay, including umlauts: "Größe" becomes `größe`. Spaces and punctuation become hyphens.
- A text that repeats gets a number: `faq`, `faq-2`, `faq-3`.
- A heading that already has an id keeps it. Ids elsewhere in the HTML count as taken, so no id appears twice.
- A heading without letters or digits gets no id.
- The filter works when the page is rendered, so the stored text stays unchanged. Applying it twice changes nothing.

#### Link icon

Readers can copy the address of a section when the heading carries a link to itself. Switch it on with the argument `"anchors"` and load the stylesheet of the package in the `<head>`:

```django
{% load static wagtailcore_tags wagtail_seo_tags %}
<link rel="stylesheet" href="{% static 'wagtail_seo_tools/heading-anchors.css' %}">
...
{{ page.body|richtext|heading_ids:"anchors" }}
```

The filter puts an empty link behind the heading text, so the text of the heading stays the same:

```html
<h2 id="support">Support<a class="heading-anchor" href="#support" aria-label="Link to this section"></a></h2>
```

The icon appears when the pointer is on the heading or the link has keyboard focus. Touch screens show it all the time. A click jumps to the section and puts its address in the address bar. The context menu of the icon copies the address. The package ships no JavaScript, so there is no copy button.

Limits:

- The link sits inside the heading, so screen readers may read its label together with the heading text.

- Only the HTML that you pass through the filter is changed.
- The id follows the text. When an editor rewrites a heading, its id changes and links to the old id stop working.
- Only h2, h3 and h4 get an id. The h1 belongs to your page template.
- The slug does not transliterate: "ö" stays "ö" and does not become "oe".

## Development

The tests run with pytest and pytest-django. The test settings are in `tests/settings.py`.

```
git clone https://github.com/zielniok/wagtail-seo-tools.git
cd wagtail-seo-tools
pip install -e ".[test,compat]"
python -m pytest
```

The `compat` extra installs wagtail-seo for the compatibility test. Without it, those tests are skipped.

## License

MIT. See [LICENSE.md](https://github.com/zielniok/wagtail-seo-tools/blob/main/LICENSE.md).
