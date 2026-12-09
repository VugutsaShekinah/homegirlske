"""
events views: the year calendar, event detail with registration form, and archive.

The calendar is built with Python's `calendar` module: for the chosen year we
compute 12 months of week rows and mark the days that have published events.
"""

import calendar
from collections import defaultdict

from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.generic import DetailView, FormView, ListView, TemplateView

from core.models import SiteSettings
from core.throttle import is_rate_limited, record_submission

from .forms import EventRegistrationForm
from .models import Event


class CalendarView(TemplateView):
    template_name = "events/calendar.html"

    def get_year(self):
        default = SiteSettings.load().calendar_default_year
        try:
            year = int(self.request.GET.get("year", default))
        except ValueError:
            year = default
        return max(2000, min(year, 2100))

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        year = self.get_year()
        tz = timezone.get_current_timezone()
        events = Event.objects.published().filter(starts_at__year=year).order_by("starts_at")

        # day-number lookup: {(month, day): [event, ...]}
        by_day = defaultdict(list)
        for ev in events:
            local = ev.starts_at.astimezone(tz)
            by_day[(local.month, local.day)].append(ev)

        cal = calendar.Calendar(firstweekday=0)  # Monday first
        months = []
        for m in range(1, 13):
            weeks = []
            for week in cal.monthdayscalendar(year, m):
                weeks.append([
                    {"day": d, "events": by_day.get((m, d), [])} if d else None
                    for d in week
                ])
            months.append({"number": m, "name": calendar.month_name[m], "weeks": weeks,
                           "count": sum(1 for (mm, _) in by_day if mm == m)})

        today = timezone.localdate()
        ctx.update({
            "year": year, "prev_year": year - 1, "next_year": year + 1,
            "months": months, "today": today,
            "upcoming": Event.objects.upcoming()[:6],
            "year_events": events,
            "weekday_names": [calendar.day_abbr[i] for i in range(7)],
        })
        return ctx


class PastEventsView(ListView):
    template_name = "events/past.html"
    context_object_name = "events"
    paginate_by = 12

    def get_queryset(self):
        return Event.objects.past()


class EventDetailView(FormView):
    """Shows the event and handles its registration form on the same page."""

    template_name = "events/detail.html"
    form_class = EventRegistrationForm

    def dispatch(self, request, *args, **kwargs):
        self.event = get_object_or_404(Event.objects.published(), slug=kwargs["slug"])
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["event"] = self.event
        return kwargs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["event"] = self.event
        return ctx

    def form_valid(self, form):
        if is_rate_limited(self.request, "rsvp"):
            form.add_error(None, "Too many registrations from your connection. Please try again later.")
            return self.form_invalid(form)
        form.save()
        record_submission(self.request, "rsvp")
        form.send_emails()
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("events:thanks", kwargs={"slug": self.event.slug})


class RegistrationThanksView(DetailView):
    template_name = "events/thanks.html"
    context_object_name = "event"
    queryset = Event.objects.published()
