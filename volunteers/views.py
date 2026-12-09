from django.urls import reverse_lazy
from django.views.generic import FormView, TemplateView

from core.throttle import is_rate_limited, record_submission
from initiatives.models import Programme

from .forms import VolunteerApplicationForm


class ApplyView(FormView):
    template_name = "volunteers/apply.html"
    form_class = VolunteerApplicationForm
    success_url = reverse_lazy("volunteers:thanks")

    def get_initial(self):
        """Pre-tick a programme when arriving from its detail page (?programme=slug)."""
        initial = super().get_initial()
        slug = self.request.GET.get("programme")
        if slug:
            prog = Programme.objects.published().filter(slug=slug).first()
            if prog:
                initial["programmes"] = [prog.pk]
        return initial

    def form_valid(self, form):
        if is_rate_limited(self.request, "volunteer"):
            form.add_error(None, "Too many applications from your connection. Please try again later.")
            return self.form_invalid(form)
        form.save()  # ModelForm saves the row and the many-to-many links
        record_submission(self.request, "volunteer")
        form.send_emails()
        return super().form_valid(form)


class ThanksView(TemplateView):
    template_name = "volunteers/thanks.html"
