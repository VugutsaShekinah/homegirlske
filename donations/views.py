from django.views.generic import TemplateView

from core.models import SiteSettings
from initiatives.models import Initiative

from .models import Contribution


class ContributeView(TemplateView):
    """Public page: how to give, plus the verified total and optional progress bar."""

    template_name = "donations/contribute.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        site = SiteSettings.load()
        total = Contribution.objects.verified_total()
        ctx["initiative"] = Initiative.objects.filter(is_active=True).first()
        ctx["verified_total"] = total
        ctx["target"] = site.contribution_target
        ctx["progress"] = (
            min(round(float(total) / float(site.contribution_target) * 100), 100)
            if site.contribution_target else None
        )
        return ctx
