# 01 Project Foundation and Django Setup

## Learning objectives

By the end of this guide you should be able to:

- Explain what Django is and how a Django "project" differs from an "app".
- Set up a Python virtual environment and know why it exists.
- Read `config/settings.py` and explain every section.
- Explain how secrets reach the application through environment variables and `.env`.
- Connect Django to PostgreSQL using a `DATABASE_URL`.
- Run the standard management commands: `check`, `migrate`, `createsuperuser`, `runserver`, `test`.
- Keep secrets and generated files out of Git.

## Key terms

| Term | Meaning in this project |
|---|---|
| Django | A Python web framework. It handles URLs, database access, HTML templates, forms and an admin site so we write far less code. |
| Project | The whole website. Its configuration lives in the `config/` folder. |
| App | A folder with one responsibility and its own database tables, e.g. `events/`. The site has five. |
| Virtual environment (venv) | A private copy of Python plus the packages this project needs, isolated from other projects on the computer. |
| Environment variable | A named value provided by the operating system or a `.env` file, read at start-up. Secrets live here, never in code. |
| Migration | A Python file describing a change to the database structure. `migrate` applies them in order. |
| ORM | Object-Relational Mapper: Django's layer that turns Python classes and method calls into SQL. |

## 1. How a request travels through Django

```
 Browser                        Django (config/urls.py)              Database
 ───────                        ──────────────────────               ────────
 GET /events/2027/   ───────▶   urlpatterns match "events/" ──▶ events/urls.py
                                      │
                                      ▼
                                 events/views.py  CalendarView
                                      │  Event.objects.published()  ───▶  SELECT ... FROM events_event
                                      │◀──────────────────────────────── rows
                                      ▼
                                 templates/events/calendar.html  (HTML with data filled in)
                                      │
 ◀──────────────────────────────  HTTP response (HTML)
```

Every page on the site follows this exact path: URL, view, model query, template, response. Keep this picture in mind for all later guides.

## 2. The virtual environment

The project folder contains `venv/`. It was created with:

```
python -m venv venv
```

Normally you would "activate" it with `.\venv\Scripts\Activate.ps1`, but on this machine PowerShell's execution policy blocks that script. The workaround used throughout the project is to call the environment's Python directly:

```
.\venv\Scripts\python.exe manage.py runserver
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

This is exactly equivalent. Activation only changes which `python` the word "python" points to.

> Common mistake: running `python manage.py ...` with the system Python. It will say "No module named django" because Django is installed only inside the venv.

### Installed packages

@include requirements.txt

| Package | Why it is here |
|---|---|
| Django | the framework |
| psycopg | PostgreSQL driver. The pure-Python build is used because Windows Application Control blocked the compiled `psycopg-binary` DLL. It talks to PostgreSQL through `libpq.dll` from the PostgreSQL installation, so the PostgreSQL `bin` folder must be on PATH. |
| django-environ | reads `.env` and environment variables, parses `DATABASE_URL` |
| whitenoise | serves CSS/JS/images efficiently in production |
| pillow | image handling for `ImageField` uploads |
| gunicorn | the production web server (Render runs this; `runserver` is for development only) |

`requirements-dev.txt` adds ReportLab, used only to build these PDFs.

## 3. Settings, section by section

The whole file is reproduced below, then explained.

@include config/settings.py

### Environment variables

`environ.Env(...)` declares the type and default of each variable. `read_env(BASE_DIR / ".env")` loads the file if it exists. On the server there is no `.env`; Render injects variables directly, and the same code works unchanged.

`SECRET_KEY = env("SECRET_KEY")` has no default on purpose. If the variable is missing, Django refuses to start. That is a feature: a site cannot accidentally run with a known key.

### `.env` and `.env.example`

@include .env.example

`.env` is listed in `.gitignore`, so it never reaches GitHub. `.env.example` is committed with dummy values so the next maintainer knows which variables exist.

> A secret key that has been pasted into a chat, an email or a screenshot must be treated as compromised. Generate a new one with the command in the file.

### DATABASE_URL

One string describes the connection: `postgres://USER:PASSWORD@HOST:PORT/DBNAME`. `env.db()` splits it into the dictionary Django expects. Locally it points at PostgreSQL 18 on this machine; on Render it points at the hosted database. `CONN_MAX_AGE=60` keeps connections open between requests for speed.

### Static files versus media files

| | Static files | Media files |
|---|---|---|
| What | CSS, JavaScript, logo, favicons: files we wrote | Programme images and event posters uploaded by admins |
| Where in development | `static/` | `media/` (git-ignored) |
| Where in production | copied by `collectstatic` into `staticfiles/`, served by WhiteNoise | must go to external storage because Render's disk is erased on each deploy |
| Settings | `STATIC_URL`, `STATICFILES_DIRS`, `STATIC_ROOT` | `MEDIA_URL`, `MEDIA_ROOT` |

The `STORAGES["staticfiles"]` backend is chosen at start-up: plain storage during development and tests, hashed-and-compressed WhiteNoise storage in production. The hash in the filename (`brand.a1b2c3.css`) means browsers never show stale CSS after a deploy.

### Production hardening

The `if not DEBUG:` block turns on HTTPS redirection, secure cookies and HSTS. It is automatic: setting `DEBUG=False` on the server is enough. `python manage.py check --deploy` confirms there are no warnings when `DEBUG=False`.

### Time zone

`TIME_ZONE = "Africa/Nairobi"` with `USE_TZ = True` means the database stores every datetime in UTC and Django converts to Kenyan time when displaying. Event times entered in the admin are interpreted as Nairobi time.

## 4. PostgreSQL

PostgreSQL 18 was already installed as a Windows service. The project database is `homegirlske_db` and the application connects as the limited role `homegirls`, not as the `postgres` superuser:

```
psql -U postgres
CREATE ROLE homegirls WITH LOGIN PASSWORD '...';
ALTER DATABASE homegirlske_db OWNER TO homegirls;
\q
```

Why a separate role: if the website were ever compromised, the attacker would hold credentials that can only touch this one database.

Useful `psql` commands:

| Command | Does |
|---|---|
| `\l` | list databases |
| `\c homegirlske_db` | connect to the project database |
| `\dt` | list tables |
| `\d events_event` | describe one table |
| `SELECT title, status FROM initiatives_programme;` | ordinary SQL |
| `\q` | quit |

## 5. Management commands you will use

| Command | What it does |
|---|---|
| `manage.py check` | validates settings, models and admin configuration without touching the database |
| `manage.py makemigrations` | writes migration files after you change a model |
| `manage.py migrate` | applies migrations to the database |
| `manage.py seed_initial` | project command: creates SiteSettings, the Together for Good initiative and placeholder categories |
| `manage.py createsuperuser` | creates the first admin account |
| `manage.py runserver` | development server on http://127.0.0.1:8000/ |
| `manage.py test` | runs the automated tests |
| `manage.py shell` | Python prompt with the project loaded |
| `manage.py collectstatic` | gathers static files for production |

## 6. Git hygiene

@include .gitignore

A lesson learned on this project: the virtual environment (6,153 files) was committed by accident before `.gitignore` existed. A `.gitignore` only prevents *new* files from being tracked; files already committed stay tracked until removed with:

```
git rm -r --cached venv
git commit -m "chore: untrack venv"
```

The commit history uses conventional prefixes: `feat:`, `fix:`, `test:`, `docs:`, `chore:`.

## 7. Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `ImproperlyConfigured: Set the SECRET_KEY environment variable` | `.env` missing or not in the project root. Copy `.env.example` to `.env`. |
| `fe_sendauth: no password supplied` / `password authentication failed` | wrong `DATABASE_URL` password or role. Check with `psql -U homegirls -d homegirlske_db`. |
| `DLL load failed while importing _psycopg` | `psycopg-binary` got installed; uninstall it so the pure-Python driver is used. |
| `psql` not recognised | PostgreSQL `bin` folder not on PATH; open a new terminal after adding it. |
| `No module named django` | used the system Python instead of `.\venv\Scripts\python.exe`. |
| Static files 404 in production | `collectstatic` did not run; it is in `build.sh`. |

## Knowledge check

1. Why does `SECRET_KEY` have no default while `DEBUG` defaults to `False`?
2. What would happen if `.env` were committed and the repository were public?
3. Explain in one sentence the difference between static files and media files, and why media needs special handling on Render.
4. Why does the project connect as `homegirls` rather than `postgres`?
5. `.gitignore` contains `venv/`, yet `git status` still shows venv files as tracked. What happened and how is it fixed?

## Exercise

Open `manage.py shell` and run:

```
from django.conf import settings
print(settings.DATABASES["default"]["NAME"], settings.TIME_ZONE, settings.DEBUG)
```

Then change `TIME_ZONE` temporarily to `UTC`, restart the shell, and observe how `timezone.localtime(timezone.now())` changes. Put it back afterwards.

## Summary

- One project (`config/`), five apps.
- Secrets come from environment variables through `.env` locally and Render's dashboard in production; the code is identical in both places.
- `DATABASE_URL` is the single connection string; the app uses a limited PostgreSQL role.
- `DEBUG=False` automatically enables the HTTPS security settings.
- Static files are ours and served by WhiteNoise; media files are uploads and need external storage in production.
