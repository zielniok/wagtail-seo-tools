"""Hooks that Wagtail picks up on its own from every installed app."""

from wagtail import hooks

from wagtail_seo_tools.links import ExternalLinkRelHandler


@hooks.register("register_rich_text_features")
def register_external_link_rel(features):
    features.register_link_type(ExternalLinkRelHandler)
