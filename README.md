# HomeGirls KE website

Django 5.2 + PostgreSQL website for HomeGirls KE, a nonprofit established in 2025.

Public features: homepage, About, Contact form, Together for Good initiative with
database-driven programmes, volunteer applications (multi-programme), contribution
information with verified totals, events calendar with registration. Everything is
managed through Django Admin. There are no visitor accounts.

## Quick start (Windows, PowerShell)

```powershell
# 1. Dependencies (virtual environment already in ./venv)
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# 2. Secrets: copy the template and fill in SECRET_KEY and DATABASE_URL
Copy-Item .env.example .env

# 3. Database (PostgreSQL 18, bin folder on PATH)
psql -U postgres -c "CREATE ROLE homegirls WITH LOGIN PASSWORD 'choose-one';"
psql -U postgres -c "ALTER DATABASE homegirlske_db OWNER TO homegirls;"

# 4. Tables, starter content, admin account
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py seed_initial
.\venv\Scripts\python.exe manage.py createsuperuser

# 5. Run
.\venv\Scripts\python.exe manage.py runserver
```

Open http://127.0.0.1:8000/ and http://127.0.0.1:8000/admin/.

Note: `.\venv\Scripts\Activate.ps1` is blocked by this machine's PowerShell policy,
so commands call the venv's `python.exe` directly.

## Checks and tests

```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe manage.py test
```

## Project layout

```
config/        settings, root urls, wsgi
core/          homepage, about, contact, SiteSettings, shared form protection
initiatives/   Initiative + Programme (Together for Good)
volunteers/    VolunteerCategory + VolunteerApplication
donations/     Contribution + verification
events/        Event + EventRegistration + year calendar
templates/     base.html, includes/, one folder per app
static/        css/brand.css, js/main.js, img/ (logo, favicons)
docs/          PROGRESS.md, ERD.md, ADMIN_GUIDE.md, DEPLOYMENT.md, HANDOVER.md,
               LEARNING_TRACKER.md, learning_materials/ (PDF guides)
build.sh       Render build script;  render.yaml  Render blueprint
```

## Documentation

- [docs/PROGRESS.md](docs/PROGRESS.md): development tracker
- [docs/ERD.md](docs/ERD.md): database design
- [docs/ADMIN_GUIDE.md](docs/ADMIN_GUIDE.md): how staff manage content
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md): Render deployment and production checklist
- [docs/HANDOVER.md](docs/HANDOVER.md): ownership, backups, maintenance
- [docs/learning_materials/](docs/learning_materials/): eight PDF study guides
