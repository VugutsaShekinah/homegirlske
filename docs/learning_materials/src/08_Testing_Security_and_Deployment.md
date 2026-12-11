# 08 Testing, Security and Deployment

## Learning objectives

- Run the test suite and read a failure.
- Explain `TestCase`, the test client, `override_settings` and `mail.outbox`.
- List what the 70 tests prove about the site.
- Explain each security measure in the project and where it lives.
- Explain how a Render deployment works from this repository and what remains undecided.

## 1. Running the checks

```
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe manage.py test
.\venv\Scripts\python.exe manage.py test events          # one app
.\venv\Scripts\python.exe manage.py test events.tests.RegistrationTests.test_register_success
```

`manage.py test` creates a temporary database (`test_homegirlske_db`), runs every test inside a transaction that is rolled back, then drops the database. Your real data is never touched. The PostgreSQL role therefore needs permission to create databases; if it lacks it, run `ALTER ROLE homegirls CREATEDB;` as `postgres`.

## 2. Anatomy of a test

@include core/tests/test_core.py:57-80

- `TestCase` gives a clean database per test.
- `self.client` is a fake browser: `get()` and `post()` return responses with `status_code`, `content` and `context`.
- `assertRedirects`, `assertContains`, `assertNotContains` are the workhorses.
- `override_settings` changes a setting for one class or method, here to provide staff emails and a low rate limit.
- `mail.outbox` collects emails during tests instead of sending them.
- `spam_fields()` supplies the hidden anti-spam fields a real browser would.

### Test isolation gotchas found on this project

- The cache is **not** reset between tests. `SiteSettings.load()` and the rate limiter both use it, so the affected test classes call `cache.clear()` in `setUp()`.
- The test runner forces `DEBUG=False`, which would select the hashed static-files storage and fail without a manifest. Settings detect `manage.py test` and use plain storage.

## 3. What the suite proves

| Area | Proven by tests |
|---|---|
| Settings | one SiteSettings row; delete refused; default year 2027; official tagline, email, Instagram and TikTok defaults; no invented phone/address; objective parsing; social handles |
| Pages | home, about, contact, landing, calendar, past, detail render; homepage shows tagline and story; About shows story, vision, mission and five objectives with no placeholders; Contact and footer show the mailto link and labelled Instagram/TikTok links; admin requires login |
| Programmes | slug uniqueness; only published listed and openable; drafts 404; initiative PROTECT; admin create/publish; delete refused with applications (single and bulk) |
| Volunteers | only published programmes and active categories offered; preselect from URL; M2M saved; emails sent; draft programme rejected; required fields; honeypot; category SET_NULL; personal data absent from public pages; admin status action |
| Contributions | only verified sum; verifier recorded; SET_NULL on user delete; positive-amount constraint; public page shows total/number/progress and no donor names; both verification routes |
| Events | no capacity field; `ends_at` default; open/closed rule; past closed; unique email; PROTECT; count excludes cancelled; calendar year logic; day marking; unpublished hidden; registration success/duplicate/closed/deadline/no-limit/honeypot/rate-limit; admin actions and protections |
| Security | CSRF enforced (403); honeypot; timing; rate limiting; unpublished content 404s |

## 4. Security measures and where they live

| Measure | Location |
|---|---|
| Secrets from environment, never in code | `config/settings.py`, `.env` ignored |
| CSRF on every POST | middleware + `{% csrf_token %}` in `includes/form.html` |
| Server-side validation | `ModelForm` + `clean*()` in each `forms.py`; DB constraints in models |
| Honeypot + signed timing | `core/forms.py` |
| Per-IP rate limiting | `core/throttle.py`, called in each `form_valid` |
| Staff-only admin, no public accounts | Django auth; `/admin/` is the only login |
| Password strength | validators in settings, min length 10 |
| HTTPS, secure cookies, HSTS | `if not DEBUG:` block in settings |
| Clickjacking / MIME sniffing headers | `XFrameOptionsMiddleware`, `SecurityMiddleware` |
| Personal data confined to admin | no public view renders applicant/registrant/donor fields; tests assert this |
| Deletion protection | PROTECT FKs; admin `get_deleted_objects` |
| Limited database role | `homegirls` owns only `homegirlske_db` |
| `check --deploy` clean with `DEBUG=False` | verified |

Things deliberately *not* done, and why: no CAPTCHA (hurts real users; revisit if spam appears), no visitor accounts (requirement), no automatic payment confirmation (manual verification is the agreed process).

## 5. Deployment: how it will work on Render

```
GitHub repo ──push──▶ Render detects commit
                        │
                        ▼  build.sh
                 pip install -r requirements.txt
                 python manage.py collectstatic   (static/ ──▶ staticfiles/, hashed, compressed)
                 python manage.py migrate         (creates/updates tables in Render PostgreSQL)
                        │
                        ▼  start command
                 gunicorn config.wsgi:application
                        │
   Browser ──HTTPS──▶ Render proxy ──▶ gunicorn ──▶ Django
                                        │             ├── WhiteNoise serves /static/
                                        │             └── media: external host (pending)
                                        └── DATABASE_URL ──▶ Render PostgreSQL
```

@include build.sh

@include render.yaml

Environment variables required on Render: `SECRET_KEY` (new), `DEBUG=False`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `DATABASE_URL` (automatic from the blueprint), `NOTIFICATION_EMAILS`, and later email and media variables. See `docs/DEPLOYMENT.md`.

### Development versus production

| | Local | Render |
|---|---|---|
| `DEBUG` | True | False |
| Database | PostgreSQL 18 on this PC, `homegirlske_db` | Render PostgreSQL, separate data |
| Static | served by Django/WhiteNoise from `static/` | `collectstatic` output, hashed |
| Media | `media/` folder | external storage required (undecided) |
| Email | console backend | SMTP provider (undecided) |
| Server | `runserver` | gunicorn |
| Secrets | `.env` | Render environment tab |

Local records do not travel to production. After the first deploy, run `seed_initial` and `createsuperuser` in Render's shell and enter content again through the admin.

### Still undecided (by the organisation, not by code)

- Domain name and who owns it.
- Which account owns Render, GitHub, email and media services.
- Media host (Cloudinary or alternative) and email provider, after checking current pricing.
- Database plan: Render's free PostgreSQL expires after 90 days and has no backups.

### Backups

```
pg_dump "$DATABASE_URL" > backup-2027-01-15.sql      # export
psql   "$DATABASE_URL" < backup-2027-01-15.sql       # restore into an empty database
```

Schedule exports and keep copies outside Render. Media files need their own export from the chosen host.

## 6. Reading a failing test

```
FAIL: test_default_year_from_settings (events.tests.CalendarViewTests...)
    self.assertContains(resp, "2027 calendar")
AssertionError: False is not true : Couldn't find '2027 calendar' in the following response
```

Read bottom-up: the page did not contain "2027 calendar". The cause on this project was the thousands separator formatting the year as "2,027"; the fix was `|unlocalize` in the template. The habit: reproduce in the browser or shell, fix the cause, re-run the single test, then the whole suite.

## Knowledge check

1. Why is a separate test database created, and what permission does that need?
2. Name the three layers that stop a bot from submitting the contact form a thousand times.
3. What does `check --deploy` verify and why must `DEBUG=False` be set when running it?
4. What happens to images uploaded in production if no external media host is configured?
5. Which five environment variables must exist on Render for the site to start, and which one must never be copied from your laptop?

## Exercise

Write a test in `core/tests/test_core.py` asserting that, with `DEBUG=False` and `SECURE_SSL_REDIRECT=True` (use `override_settings`), a plain HTTP request to the homepage returns a 301 redirect to the `https://` URL. Then explain why this is safe to rely on behind Render's proxy (`SECURE_PROXY_SSL_HEADER`).

## Summary

- 70 tests exercise models, forms, protections, admin and pages; run them before every commit.
- Security is layered: secrets, CSRF, validation, anti-spam, rate limiting, HTTPS settings, confined personal data, deletion protection.
- Deployment is prepared (`build.sh`, `render.yaml`, env-driven settings); domain, accounts, media and email hosts await organisational decisions.
