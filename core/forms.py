"""
Shared form protection for every public form on the site.

Three cheap, invisible defences against bots (no CAPTCHA, no accounts):

1. Honeypot: a hidden field called `website`. Humans never see it, bots fill it.
2. Timing: a signed timestamp issued when the form renders. Submissions that
   arrive faster than FORM_MIN_SECONDS are rejected.
3. Rate limit: counted per IP in the cache by the view (see core.throttle).
"""

import time

from django import forms
from django.conf import settings
from django.core import signing


class SpamProtectedForm(forms.Form):
    """Mixin-style base: inherit alongside ModelForm (put this FIRST)."""

    website = forms.CharField(
        required=False, label="Leave this field empty",
        widget=forms.TextInput(attrs={"autocomplete": "off", "tabindex": "-1"}),
    )
    form_ts = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound:
            # Stamp the render time; signing stops a bot from forging an old time.
            self.fields["form_ts"].initial = signing.dumps(int(time.time()))
        # Visual polish: Bootstrap classes on every real widget.
        for name, field in self.fields.items():
            if name in ("website", "form_ts"):
                continue
            w = field.widget
            if isinstance(w, (forms.CheckboxSelectMultiple, forms.RadioSelect)):
                w.attrs.setdefault("class", "form-check-input")
            elif isinstance(w, forms.CheckboxInput):
                w.attrs.setdefault("class", "form-check-input")
            elif isinstance(w, forms.Select):
                w.attrs.setdefault("class", "form-select")
            else:
                w.attrs.setdefault("class", "form-control")

    def clean(self):
        """Honeypot and timing checks. Errors are attached to the whole form
        (not to the hidden fields) so the template can display them."""
        cleaned = super().clean()
        if cleaned.get("website"):
            self.add_error(None, "Submission rejected.")
            return cleaned
        raw = cleaned.get("form_ts") or ""
        try:
            rendered_at = signing.loads(raw, max_age=60 * 60 * 6)
        except signing.BadSignature:
            self.add_error(None, "The form expired. Please reload the page and try again.")
            return cleaned
        if time.time() - rendered_at < settings.FORM_MIN_SECONDS:
            self.add_error(None, "That was too fast. Please try again.")
        return cleaned


# ---------------------------------------------------------------------------
# Contact form
# ---------------------------------------------------------------------------
from django.core.mail import mail_admins, send_mail  # noqa: E402

from .models import ContactMessage  # noqa: E402


class ContactForm(SpamProtectedForm, forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ["name", "email", "subject", "message"]
        widgets = {"message": forms.Textarea(attrs={"rows": 5})}

    def send_notification(self):
        """Email staff about the new message. Console backend in development."""
        from django.conf import settings
        if not settings.NOTIFICATION_EMAILS:
            return
        obj = self.instance
        send_mail(
            subject=f"[HomeGirls KE] New contact message: {obj.subject}",
            message=f"From: {obj.name} <{obj.email}>\n\n{obj.message}",
            from_email=None,
            recipient_list=settings.NOTIFICATION_EMAILS,
            fail_silently=True,
        )
