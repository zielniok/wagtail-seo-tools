"""Keep noindex pages out of the front-end site search."""

from wagtail.models import get_page_models

from wagtail_seo_tools.models import RobotsMixin


def noindex_page_ids():
    """The ids of all pages that are set to noindex, across every model with RobotsMixin."""
    ids = []
    for model in get_page_models():
        if not issubclass(model, RobotsMixin):
            continue
        # A model that inherits the field from a page model with the mixin is
        # already covered by its parent, so it needs no query of its own.
        if model._meta.get_field("robots_noindex").model is not model:
            continue
        ids += model.objects.filter(robots_noindex=True).values_list("pk", flat=True)
    return ids


def exclude_noindex(queryset):
    """Remove the pages that are set to noindex from a page queryset.

    Use it in the search view before calling ``search()``::

        results = exclude_noindex(Page.objects.live()).search(query)

    The Wagtail admin search is not affected, so editors still find every page.
    """
    return queryset.exclude(pk__in=noindex_page_ids())
