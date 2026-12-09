from django.views.generic import DetailView, TemplateView

from donations.models import Contribution

from .models import Initiative, Programme


class LandingView(TemplateView):
    """Together for Good landing page: intro, programme cards, volunteer and contribute CTAs."""

    template_name = "initiatives/landing.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        initiative = Initiative.objects.filter(is_active=True).first()
        ctx["initiative"] = initiative
        ctx["programmes"] = Programme.objects.published()
        ctx["verified_total"] = Contribution.objects.verified_total()
        return ctx


class ProgrammeDetailView(DetailView):
    template_name = "initiatives/programme_detail.html"
    context_object_name = "programme"

    def get_queryset(self):
        # Unpublished programmes 404 for the public, even with the right URL.
        return Programme.objects.published().select_related("initiative")
