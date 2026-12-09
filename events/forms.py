from django import forms
from django.conf import settings
from django.core.mail import send_mail

from core.forms import SpamProtectedForm

from .models import EventRegistration


class EventRegistrationForm(SpamProtectedForm, forms.ModelForm):
    class Meta:
        model = EventRegistration
        fields = ["full_name", "email", "phone", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, event=None, **kwargs):
        self.event = event
        super().__init__(*args, **kwargs)

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()

    def clean(self):
        cleaned = super().clean()
        if not self.event.is_registration_open:
            raise forms.ValidationError("Registration for this event is closed.")
        email = cleaned.get("email")
        if email and EventRegistration.objects.filter(event=self.event, email=email).exists():
            self.add_error("email", "This email address is already registered for this event.")
        return cleaned

    def save(self, commit=True):
        self.instance.event = self.event
        return super().save(commit)

    def send_emails(self):
        obj = self.instance
        when = obj.event.starts_at.strftime("%A %d %B %Y, %H:%M")
        if settings.NOTIFICATION_EMAILS:
            send_mail(
                subject=f"[HomeGirls KE] New registration: {obj.event.title}",
                message=f"{obj.full_name} <{obj.email}> {obj.phone}\n\n{obj.notes}",
                from_email=None, recipient_list=settings.NOTIFICATION_EMAILS, fail_silently=True,
            )
        send_mail(
            subject=f"You're registered: {obj.event.title}",
            message=(f"Hi {obj.full_name},\n\nThanks for registering for {obj.event.title} "
                     f"on {when} at {obj.event.venue}.\n\nHomeGirls KE"),
            from_email=None, recipient_list=[obj.email], fail_silently=True,
        )
