# Handover and maintenance

This document is for whoever maintains the website after the original developer.

## Ownership (pending decisions, to be completed before launch)

| Asset | Owner / account | Status |
|---|---|---|
| GitHub repository | VugutsaShekinah/homegirlske | current; transfer to an organisation account recommended |
| Domain name | not registered | pending |
| Render account | not created | pending; use an organisation email |
| Production database | not created | pending |
| Media storage (Cloudinary or other) | not chosen | pending |
| Email provider | not chosen | pending |
| Admin accounts | created per person in Django Admin | ongoing |

Recommendation: register every service with an organisation-owned email address (for example
admin@ the eventual domain), store credentials in a password manager the organisation controls,
and add individual people as collaborators rather than sharing logins.

## Routine maintenance

- **Content**: all done in Django Admin; see ADMIN_GUIDE.md. No code changes needed to add
  programmes, events, categories or settings.
- **Dependencies**: every few months run `pip list --outdated` in the venv, update
  `requirements.txt`, run the tests, deploy.
- **Django security releases**: watch https://www.djangoproject.com/weblog/ and upgrade promptly.
- **Backups**: export the production database regularly:
  `pg_dump "$DATABASE_URL" > backup-YYYY-MM-DD.sql`. Store copies off Render. Uploaded images
  live in the media host, which should have its own backup/export.
- **Restoring**: create a fresh database, `psql "$DATABASE_URL" < backup.sql`.

## Where things live

| Need | Location |
|---|---|
| Colours, fonts, layout | `static/css/brand.css`, `templates/base.html` |
| Page text that is not admin-editable (About page) | `templates/core/about.html` |
| Database design | `docs/ERD.md`, each app's `models.py` |
| Form protection settings | `FORM_RATE_LIMIT`, `FORM_RATE_WINDOW`, `FORM_MIN_SECONDS` env vars |
| Admin behaviour | each app's `admin.py` |
| Tests | `core/tests/`, `*/tests.py` |

## Known limitations

- Rate limiting uses the in-process cache. With more than one gunicorn worker each worker
  counts separately. Acceptable at current scale; switch `CACHES` to Redis if needed.
- About page content is in the template, not the admin, because official text is pending.
  Moving it into SiteSettings or a Page model is a small future task.
- No gallery, news or testimonials yet; each would be a new app.
