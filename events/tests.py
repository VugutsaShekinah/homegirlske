from datetime import timedelta

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.db import IntegrityError
from django.db.models import ProtectedError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.models import SiteSettings
from core.tests.helpers import spam_fields

from .models import Event, EventRegistration


def make_event(days=30, **kw):
    start = timezone.now() + timedelta(days=days)
    defaults = dict(title="Community Day", description="d", starts_at=start, venue="Nairobi", is_published=True)
    defaults.update(kw)
    return Event.objects.create(**defaults)


class EventModelTests(TestCase):
    def test_no_capacity_field(self):
        names = {f.name for f in Event._meta.get_fields()}
        self.assertFalse(names & {"capacity", "max_participants", "waitlist"})

    def test_ends_at_defaults_two_hours(self):
        e = make_event()
        self.assertEqual(e.ends_at - e.starts_at, timedelta(hours=2))

    def test_registration_open_logic(self):
        e = make_event()
        self.assertTrue(e.is_registration_open)
        e.registration_open = False
        self.assertFalse(e.is_registration_open)
        e.registration_open = True
        e.registration_closes_at = timezone.now() - timedelta(minutes=1)
        self.assertFalse(e.is_registration_open)
        e.registration_closes_at = timezone.now() + timedelta(days=1)
        self.assertTrue(e.is_registration_open)
        e.is_published = False
        self.assertFalse(e.is_registration_open)

    def test_past_event_closed(self):
        e = make_event(days=-3)
        self.assertTrue(e.is_past)
        self.assertFalse(e.is_registration_open)
        self.assertEqual(e.registration_status_label, "Event has ended")

    def test_duplicate_email_constraint(self):
        e = make_event()
        EventRegistration.objects.create(event=e, full_name="A", email="a@example.com", phone="1")
        with self.assertRaises(IntegrityError):
            EventRegistration.objects.create(event=e, full_name="B", email="a@example.com", phone="2")

    def test_event_protected_when_registrations_exist(self):
        e = make_event()
        EventRegistration.objects.create(event=e, full_name="A", email="a@example.com", phone="1")
        with self.assertRaises(ProtectedError):
            e.delete()

    def test_registration_count_excludes_cancelled(self):
        e = make_event()
        EventRegistration.objects.create(event=e, full_name="A", email="a@example.com", phone="1")
        EventRegistration.objects.create(event=e, full_name="B", email="b@example.com", phone="1", status="confirmed")
        EventRegistration.objects.create(event=e, full_name="C", email="c@example.com", phone="1", status="cancelled")
        self.assertEqual(e.active_registration_count, 2)


class CalendarViewTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_default_year_from_settings(self):
        resp = self.client.get(reverse("events:calendar"))
        self.assertEqual(resp.context["year"], 2027)
        self.assertContains(resp, "2027 calendar")
        self.assertContains(resp, "?year=2026")
        self.assertContains(resp, "?year=2028")

    def test_year_param_and_admin_change(self):
        self.assertEqual(self.client.get(reverse("events:calendar") + "?year=2030").context["year"], 2030)
        self.assertEqual(self.client.get(reverse("events:calendar") + "?year=abc").context["year"], 2027)
        s = SiteSettings.load(); s.calendar_default_year = 2028; s.save()
        self.assertEqual(self.client.get(reverse("events:calendar")).context["year"], 2028)

    def test_event_day_marked(self):
        e = make_event(starts_at=timezone.make_aware(timezone.datetime(2027, 3, 14, 10, 0)))
        hidden = make_event(title="Hidden", is_published=False,
                            starts_at=timezone.make_aware(timezone.datetime(2027, 3, 20, 10, 0)))
        resp = self.client.get(reverse("events:calendar") + "?year=2027")
        self.assertContains(resp, f'href="{e.get_absolute_url()}" class="day has-event"')
        self.assertNotContains(resp, "Hidden")
        march = resp.context["months"][2]
        self.assertEqual(march["count"], 1)

    def test_past_page(self):
        make_event(days=-10, title="Gone Event")
        make_event(days=10, title="Future Event")
        resp = self.client.get(reverse("events:past"))
        self.assertContains(resp, "Gone Event")
        self.assertNotContains(resp, "Future Event")


@override_settings(NOTIFICATION_EMAILS=["staff@example.com"])
class RegistrationTests(TestCase):
    def setUp(self):
        cache.clear()  # rate-limit counters live in the cache
        self.event = make_event()
        self.url = self.event.get_absolute_url()
        self.valid = {"full_name": "Zawadi", "email": "Zawadi@Example.com", "phone": "0711", "notes": ""}

    def test_unpublished_event_404(self):
        e = make_event(is_published=False)
        self.assertEqual(self.client.get(e.get_absolute_url()).status_code, 404)

    def test_register_success(self):
        resp = self.client.post(self.url, {**self.valid, **spam_fields()})
        self.assertRedirects(resp, reverse("events:thanks", kwargs={"slug": self.event.slug}))
        reg = EventRegistration.objects.get()
        self.assertEqual(reg.email, "zawadi@example.com")
        self.assertEqual(reg.status, "pending")
        self.assertEqual(self.event.active_registration_count, 1)
        self.assertEqual(len(mail.outbox), 2)

    def test_duplicate_email_rejected_case_insensitive(self):
        self.client.post(self.url, {**self.valid, **spam_fields()})
        resp = self.client.post(self.url, {**self.valid, "email": "ZAWADI@example.com", "full_name": "Other", **spam_fields()})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "already registered")
        self.assertEqual(EventRegistration.objects.count(), 1)

    def test_closed_by_admin(self):
        self.event.registration_open = False
        self.event.save()
        resp = self.client.get(self.url)
        self.assertContains(resp, "Registration closed")
        self.assertNotContains(resp, "Register for this event")
        resp = self.client.post(self.url, {**self.valid, **spam_fields()})
        self.assertEqual(EventRegistration.objects.count(), 0)

    def test_closed_by_deadline(self):
        self.event.registration_closes_at = timezone.now() - timedelta(hours=1)
        self.event.save()
        self.client.post(self.url, {**self.valid, **spam_fields()})
        self.assertEqual(EventRegistration.objects.count(), 0)

    @override_settings(FORM_RATE_LIMIT=1000)
    def test_no_limit_on_registration_numbers(self):
        for i in range(25):
            self.client.post(self.url, {**self.valid, "email": f"p{i}@example.com", **spam_fields()})
        self.assertEqual(EventRegistration.objects.count(), 25)
        self.assertTrue(Event.objects.get(pk=self.event.pk).is_registration_open)

    def test_honeypot_and_validation(self):
        self.client.post(self.url, {**self.valid, **spam_fields(), "website": "bot"})
        self.client.post(self.url, {"full_name": "", **spam_fields()})
        self.assertEqual(EventRegistration.objects.count(), 0)

    @override_settings(FORM_RATE_LIMIT=1)
    def test_rate_limited(self):
        self.client.post(self.url, {**self.valid, **spam_fields()})
        resp = self.client.post(self.url, {**self.valid, "email": "x@example.com", **spam_fields()})
        self.assertContains(resp, "Too many")
        self.assertEqual(EventRegistration.objects.count(), 1)


class EventAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser("admin", "a@example.com", "pass12345!"))
        self.event = make_event()
        self.reg = EventRegistration.objects.create(event=self.event, full_name="A", email="a@example.com", phone="1")

    def test_confirm_and_cancel_actions(self):
        url = reverse("admin:events_eventregistration_changelist")
        self.client.post(url, {"action": "confirm", "_selected_action": [self.reg.pk]})
        self.reg.refresh_from_db(); self.assertEqual(self.reg.status, "confirmed")
        self.client.post(url, {"action": "cancel", "_selected_action": [self.reg.pk]})
        self.reg.refresh_from_db(); self.assertEqual(self.reg.status, "cancelled")

    def test_close_registration_action(self):
        self.client.post(reverse("admin:events_event_changelist"),
                         {"action": "close_registration", "_selected_action": [self.event.pk]})
        self.assertFalse(Event.objects.get(pk=self.event.pk).registration_open)

    def test_event_with_registrations_not_deletable(self):
        resp = self.client.post(reverse("admin:events_event_delete", args=[self.event.pk]), {"post": "yes"})
        self.assertEqual(resp.status_code, 200)  # Django renders the "protected" page instead of deleting
        self.assertContains(resp, "would require deleting the following protected related objects")
        self.assertTrue(Event.objects.filter(pk=self.event.pk).exists())

    def test_registration_total_in_list(self):
        resp = self.client.get(reverse("admin:events_event_changelist"))
        self.assertContains(resp, "Registrations")
