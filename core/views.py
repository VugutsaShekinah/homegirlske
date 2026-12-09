"""
core views: homepage, about, contact.

Class-based views are used throughout the site. TemplateView renders a
template; FormView renders a form, validates the POST and calls form_valid().
"""

from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import FormView, TemplateView

from events.models import Event
from initiatives.models import Initiative, Programme

from .forms import ContactForm
from .throttle import is_rate_limited, record_submission


class HomeView(TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["initiative"] = Initiative.objects.filter(is_active=True).first()
        ctx["programmes"] = Programme.objects.published()[:3]
        ctx["events"] = Event.objects.upcoming()[:3]
        return ctx


class AboutView(TemplateView):
    template_name = "core/about.html"


class ContactView(FormView):
    template_name = "core/contact.html"
    form_class = ContactForm
    success_url = reverse_lazy("core:contact_thanks")

    def form_valid(self, form):
        if is_rate_limited(self.request, "contact"):
            form.add_error(None, "Too many messages from your connection. Please try again later.")
            return self.form_invalid(form)
        form.save()
        record_submission(self.request, "contact")
        form.send_notification()
        return super().form_valid(form)


class ContactThanksView(TemplateView):
    template_name = "core/contact_thanks.html"
