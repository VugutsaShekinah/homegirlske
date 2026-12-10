# Deployment (Render)

Status: **prepared, not yet deployed**. Domain, hosting account ownership and any paid services
are pending decisions (see HANDOVER.md). Nothing below requires a domain.

## What is already in the repository

- `build.sh`: installs requirements, runs `collectstatic` and `migrate` on every deploy.
- `render.yaml`: blueprint describing one web service (gunicorn) and one PostgreSQL database.
- `config/settings.py`: reads everything from environment variables; when `DEBUG=False` it enables
  HTTPS redirect, secure cookies and HSTS automatically.
- WhiteNoise serves static files (CSS, JS, logo) with compression and cache-busting hashes.

## Environment variables on Render

| Variable | Value |
|---|---|
| `SECRET_KEY` | generate a new 50+ character random value (never reuse the local one) |
| `DEBUG` | `False` |
| `ALLOWED_HOSTS` | `your-service.onrender.com` (add the domain later, comma-separated) |
| `CSRF_TRUSTED_ORIGINS` | `https://your-service.onrender.com` |
| `DATABASE_URL` | from the Render database (blueprint wires this automatically) |
| `NOTIFICATION_EMAILS` | staff addresses that receive form notifications |
| `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | once an email provider is chosen; until then emails are silently skipped |
| `CLOUDINARY_URL` | once a media host is chosen (see below) |

## Steps

1. Push the repository to GitHub (requires authorisation).
2. In Render: New > Blueprint, pick the repository. Render reads `render.yaml`.
3. After the first deploy, open the service Shell and run:
   `python manage.py seed_initial` then `python manage.py createsuperuser`.
4. Log in at `https://your-service.onrender.com/admin/`, fill Site settings, create content.
5. Production data is separate from local data. Nothing entered locally appears online.

## Uploaded images (decision pending)

Render's filesystem is erased on every deploy, so programme images and event posters uploaded in
production would disappear. Options to evaluate when deploying (check current pricing first):

- **Cloudinary**: free tier measured in monthly credits; `pip install django-cloudinary-storage`,
  add it to requirements, set `CLOUDINARY_URL`. The settings already activate it when that
  variable is present.
- **Backblaze B2 / AWS S3** via `django-storages`.
- **Render persistent disk**: paid add-on; simplest but costs money.

## Email (decision pending)

Render sends no email. Candidates with free tiers: Brevo, Resend, Mailgun. Configure the SMTP
variables above. Until then, forms still save to the database; only the notifications are skipped.

## Production checklist

- `python manage.py check --deploy` reports no issues with `DEBUG=False`.
- `SECRET_KEY` unique to production.
- Admin accounts: one per person, strong passwords (minimum 10 characters enforced).
- Backups: Render free PostgreSQL has no automatic backups and expires after 90 days.
  Either upgrade the database plan or schedule `pg_dump` exports (see HANDOVER.md).
