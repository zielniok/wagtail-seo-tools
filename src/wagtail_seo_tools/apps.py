from django.apps import AppConfig


class WagtailSeoToolsConfig(AppConfig):
    """Registers the package as a Django app (add "wagtail_seo_tools" to INSTALLED_APPS)."""

    name = "wagtail_seo_tools"
    verbose_name = "Wagtail SEO Tools"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        # Imported here, because the admin views of Wagtail need the loaded apps.
        from wagtail_seo_tools.link_dialog import add_rel_checkboxes

        add_rel_checkboxes()
