from django import forms
from django.conf import settings
from django.core.mail import send_mail

from core.forms import SpamProtectedForm
from initiatives.models import Programme

from .models import VolunteerApplication, VolunteerCategory


class VolunteerApplicationForm(SpamProtectedForm, forms.ModelForm):
    class Meta:
        model = VolunteerApplication
        fields = ["full_name", "email", "phone", "programmes", "category",
                  "skills", "availability", "message"]
        widgets = {
            "programmes": forms.CheckboxSelectMultiple,
            "skills": forms.Textarea(attrs={"rows": 3}),
            "message": forms.Textarea(attrs={"rows": 4}),
        }
        labels = {"programmes": "Which programme(s) interest you?"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Choices are read from the database on every request, so a newly
        # published programme or category appears immediately.
        self.fields["programmes"].queryset = Programme.objects.published()
        self.fields["category"].queryset = VolunteerCategory.objects.filter(is_active=True)
        self.fields["category"].empty_label = "Choose a category"
        self.fields["category"].required = True

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()

    def send_emails(self):
        obj = self.instance
        programmes = ", ".join(p.title for p in obj.programmes.all()) or "none selected"
        if settings.NOTIFICATION_EMAILS:
            send_mail(
                subject=f"[HomeGirls KE] New volunteer application: {obj.full_name}",
                message=(f"Name: {obj.full_name}\nEmail: {obj.email}\nPhone: {obj.phone}\n"
                         f"Programmes: {programmes}\nCategory: {obj.category}\n"
                         f"Availability: {obj.get_availability_display()}\n\n{obj.skills}\n\n{obj.message}"),
                from_email=None, recipient_list=settings.NOTIFICATION_EMAILS, fail_silently=True,
            )
        send_mail(
            subject="Thank you for applying to volunteer with HomeGirls KE",
            message=(f"Hi {obj.full_name},\n\nWe have received your volunteer application "
                     f"for: {programmes}. Our team will be in touch.\n\nHomeGirls KE"),
            from_email=None, recipient_list=[obj.email], fail_silently=True,
        )
