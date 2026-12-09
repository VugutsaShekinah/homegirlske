"""Makes the SiteSettings row available as `site` in every template."""

from .models import SiteSettings


def site_settings(request):
    return {"site": SiteSettings.load()}
