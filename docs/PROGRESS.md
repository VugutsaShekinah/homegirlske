# HomeGirls KE Website: Progress Tracker

Updated: 2026-12-10

## Status

- **Completed:** Phases 1-10 code complete (see table). All 64 tests pass against a scratch SQLite database.
- **Blocked locally:** `.env` does not exist, so `migrate`, `createsuperuser` and the PostgreSQL test run have not been executed on this machine. Only the user can supply the database password.
- **Pending decisions:** domain, hosting/account ownership, media host, email provider (Phase 11).
- **Deadline:** working site this week; hard target 15-16 December 2026.

## Phases

| # | Phase | Status |
|---|-------|--------|
| 1 | Requirements and user journey | Done |
| 2 | Architecture, page structure, database design | Done |
| 3 | Django project setup and PostgreSQL | Done (user must create `.env` and run migrate) |
| 4 | Homepage and shared layout | Done |
| 5 | Together for Good landing page and programme management | Done |
| 6 | Volunteer registration | Done |
| 7 | Events, calendar, RSVP | Done |
| 8 | Contributions | Done |
| 9 | Admin configuration | Done |
| 10 | Testing, security, responsiveness | Done |
| 11 | Deployment on Render | Prepared (build.sh, render.yaml, DEPLOYMENT.md); awaiting decisions |

## Features implemented

- Shared layout, homepage with two primary pathways, About (placeholders), Contact form.
- Together for Good landing, programme cards and detail pages (published only), admin publish/archive, delete protection.
- Volunteer application: multi-programme checkboxes, configurable categories, preselect via URL, emails.
- Contribute page: verified total, optional target progress, payment number from SiteSettings, donor privacy.
- Events: year calendar (default from SiteSettings, 2027), detail + registration, duplicates blocked, deadline/manual close, no capacity, pending/confirmed/cancelled, past archive.
- Spam protection on all forms: honeypot, signed timestamp, per-IP rate limit, CSRF.
- Admin: actions, filters, inlines, read-only applicant data, verification audit trail, singleton settings.
- `seed_initial` command; README, ADMIN_GUIDE, DEPLOYMENT, HANDOVER, LEARNING_TRACKER; eight learning PDFs.

## Testing status

- 64 tests, all passing (2026-12-10) on SQLite via `DATABASE_URL=sqlite://...`. Must be re-run on PostgreSQL once `.env` exists: `.env\Scripts\python.exe manage.py test`.
- `manage.py check` clean; `makemigrations --check` clean; `check --deploy` clean with `DEBUG=False`.
- Not yet done: visual check in a real browser (no browser access in this session); responsive pass by eye.

## Known gaps / next tasks

1. User: create `.env`, run `migrate`, `seed_initial`, `createsuperuser`, `runserver`; review every page visually; report layout issues.
2. Official content: logo original file, mission/vision/objectives, programme texts, categories, payment number, contact details, social links.
3. Optional: move About page text into SiteSettings fields once official text arrives.
4. Phase 11 decisions, then deploy to a temporary Render URL.

## Concepts learned

- Django project vs app
- Primary keys, foreign keys, one-to-many
- Many-to-many relationships and join tables
- `on_delete` rules (PROTECT, SET_NULL, CASCADE)
- Computed values vs stored values
- Environment variables for configuration
- `.gitignore` and why tracked files stay tracked until removed with `git rm --cached`
- DATABASE_URL format and `django-environ`
- Static vs media files, WhiteNoise, `collectstatic`

## Areas needing more practice

- None recorded yet.

## Decisions log

- 2026-12-08: Five apps: core, initiatives, volunteers, donations, events.
- 2026-12-08: Volunteer applications link to multiple programmes (many-to-many).
- 2026-12-08: Programmes with related applications or contributions cannot be deleted; archive instead.
- 2026-12-08: No event capacity field. Registration is open while enabled by admin and before the deadline. Total registrations are tracked and shown to admins.
- 2026-12-08: Duplicate RSVPs blocked by (event, email). Spam protection and rate limiting to be designed in Phase 7.
- 2026-12-08: SiteSettings is a single enforced record.
- 2026-12-08: Local media storage in development. Cloudinary is a candidate for production, not yet chosen. Pricing to be reviewed at Phase 11.
- 2026-12-08: Console email backend in development. Transactional provider to be chosen later.
- 2026-12-08: Domain, hosting accounts and ownership deliberately undecided until near launch.
- 2026-12-08: Calendar default year stored in SiteSettings (initially 2027), overridable from the URL.

## Environment notes (for handover)

- Windows Application Control blocks the `psycopg-binary` DLL on this machine. The project uses pure-Python `psycopg` with PostgreSQL's own `libpq.dll`, so the PostgreSQL 18 `bin` folder must be on PATH. On Render (Linux) either variant works.
- `venv/` was committed once by mistake on 2026-12-09 and untracked before any push. `.gitignore` now prevents a repeat.

## Open items

- Original logo artwork (SVG or transparent PNG) still needed.
- Official mission text, programme content, volunteer categories, payment number and contribution target still needed.
