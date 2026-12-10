# 05 Forms and User Submissions

## Learning objectives

- Trace a form submission from the browser to a database row and back.
- Explain `ModelForm`, `clean_<field>()` and `clean()`.
- Explain CSRF protection and why `{% csrf_token %}` is mandatory.
- Explain the three anti-spam defences used on every public form and their limits.
- Explain `FormView` and the `form_valid` / `form_invalid` split.
- Explain how choices (programmes, categories) are populated from the database at request time.

## 1. The submission cycle

```
GET  /together-for-good/volunteer/
     ApplyView renders an UNBOUND form  ──▶ HTML with empty fields,
                                            csrf token, signed timestamp, honeypot

POST /together-for-good/volunteer/   (user clicks "Send application")
     CsrfViewMiddleware checks the token ─── bad? ──▶ 403
     ApplyView builds a BOUND form from request.POST
     form.is_valid()
        ├─ runs each field's own validation (required, email format, choices exist)
        ├─ runs clean_email()          (normalise)
        ├─ runs clean()                (honeypot, timing)
        └─ collects errors
     invalid ──▶ form_invalid(): re-render the page with error messages (status 200)
     valid   ──▶ form_valid():
                   rate limit check
                   form.save()        INSERT application + join rows
                   record_submission()
                   send emails
                   redirect ──▶ GET /together-for-good/volunteer/thank-you/
```

Redirecting after a successful POST (the "Post/Redirect/Get" pattern) means refreshing the thank-you page cannot resubmit the form.

## 2. The shared base: SpamProtectedForm

@include core/forms.py

Every public form inherits from this first, then from `ModelForm`:

```
class VolunteerApplicationForm(SpamProtectedForm, forms.ModelForm):
```

What it provides:

| Defence | How | Limitation |
|---|---|---|
| Honeypot | a field called `website` that CSS pushes off-screen. Humans leave it empty; most bots fill every field. | sophisticated bots can detect hidden fields |
| Timing | `form_ts` holds the render time, cryptographically signed with `SECRET_KEY`. A submission arriving under `FORM_MIN_SECONDS` (3 s) is rejected; a forged or 6-hour-old stamp is rejected. | a patient bot can wait |
| Rate limit | in the view: at most `FORM_RATE_LIMIT` (10) submissions per IP per `FORM_RATE_WINDOW` (600 s) per form | counted per web worker; shared NAT addresses share the limit |

These stop the bulk of automated junk without CAPTCHAs, which hurt real users. If spam still gets through, the next step would be a CAPTCHA service, not a login.

The `__init__` also adds Bootstrap CSS classes to every widget so templates stay clean.

### Why `clean()` rather than `clean_website()`

Errors attached to a hidden field are not displayed, because the template only loops over visible fields. `clean()` adds them as non-field errors, which the include renders in a red alert at the top of the form.

### The rate limiter

@include core/throttle.py

`client_ip` reads `X-Forwarded-For` because on Render the request arrives via a proxy and `REMOTE_ADDR` would always be the proxy. The counter lives in Django's cache with an expiry equal to the window.

## 3. CSRF

Cross-Site Request Forgery: a malicious page tricks a logged-in browser into posting to our site. Django's `CsrfViewMiddleware` requires every POST to carry a token that only our own pages have. `{% csrf_token %}` in the form include supplies it. The test suite proves a POST without it receives 403. On Render, `CSRF_TRUSTED_ORIGINS` must list the `https://` origin or every form would fail.

## 4. The volunteer form

@include volunteers/forms.py

- `Meta.fields` lists which model fields appear. `programmes` uses `CheckboxSelectMultiple` so several can be ticked.
- `__init__` replaces the querysets: only **published** programmes and **active** categories are offered. Because this runs on every request, a programme published in the admin appears on the form immediately, with no code change.
- `clean_email` lower-cases and trims.
- `send_emails` notifies staff (`NOTIFICATION_EMAILS`) and confirms to the applicant. With the console backend these print in the terminal; with SMTP configured they are sent. `fail_silently=True` means an email outage never blocks an application.

### The view

@include volunteers/views.py

`get_initial` reads `?programme=<slug>` so the "Apply to volunteer" button on a programme page arrives with that programme pre-ticked. `form.save()` on a ModelForm with an M2M field saves the row **and** the join rows.

## 5. The contact form

@include core/views.py:33-52

Same pattern, smaller model. `ContactForm` lives at the bottom of `core/forms.py`.

## 6. Event registration form

@include events/forms.py

Differences from the others:

- The form is constructed with `event=` (see `get_form_kwargs` in the view, guide 06) because validation depends on the event.
- `clean()` refuses when registration is closed, then checks for a duplicate email. This gives a friendly message; the database unique constraint is the backstop if two requests race.
- `save()` attaches the event before the row is written.

## 7. Rendering

@include templates/includes/form.html

The include is generic: it never names a field. `form.visible_fields` excludes the hidden timestamp; the honeypot is rendered inside an off-screen `div`. Field errors appear under each field; non-field errors in an alert at the top.

## 8. Testing forms

A representative test (from `volunteers/tests.py`):

```
def test_valid_submission_saves_m2m_and_emails(self):
    resp = self.client.post(self.url, {**self.valid, **spam_fields()})
    self.assertRedirects(resp, reverse("volunteers:thanks"))
    app = VolunteerApplication.objects.get()
    self.assertEqual(app.email, "wanjiru@example.com")
    self.assertEqual(set(app.programmes.values_list("pk", flat=True)), {self.p1.pk, self.p2.pk})
    self.assertEqual(len(mail.outbox), 2)
```

`spam_fields()` (in `core/tests/helpers.py`) produces a valid signed timestamp ten seconds in the past, exactly as a real browser would after a human filled the form. Tests also cover: honeypot filled, too-fast submission, missing timestamp, rate limit, required fields, draft programme rejected, CSRF enforced.

## Troubleshooting

| Symptom | Cause |
|---|---|
| 403 Forbidden on submit | missing `{% csrf_token %}`, or production origin not in `CSRF_TRUSTED_ORIGINS` |
| "The form expired" | page open more than 6 hours, or `SECRET_KEY` changed between render and submit |
| "That was too fast" during manual testing | you submitted within 3 seconds; wait, or set `FORM_MIN_SECONDS=0` in `.env` locally |
| Programme not listed on the form | its status is not Published |
| No email appears | console backend prints to the `runserver` terminal; check there |

## Knowledge check

1. In what order do `clean_email()`, `clean()` and field validation run, and where would a "required" error come from?
2. Why is the timestamp signed instead of stored as a plain number?
3. What does `form.save()` do differently for a form with a `ManyToManyField`?
4. Why redirect after a successful POST instead of rendering the thank-you template directly?
5. A school with one shared IP address has 15 students registering for an event within ten minutes. What happens, and which setting would you change?

## Exercise

Add an optional "How did you hear about us?" `CharField` (choices: friend, social media, event, other) to `VolunteerApplication`. Write the migration, add it to the form's `Meta.fields`, and extend the existing valid-submission test to assert it is saved.

## Summary

- Unbound form on GET, bound form on POST; `is_valid()` runs field, `clean_<field>` and `clean` validation.
- All public forms share honeypot, signed timing and per-IP rate limiting from `core`.
- Choices come from the database at request time, so admin changes appear instantly.
- Save, then redirect; emails never block a submission.
