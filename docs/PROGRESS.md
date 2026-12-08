# HomeGirls KE Website: Progress Tracker

Updated: 2026-12-08

## Status

- **Completed:** Phase 1 (requirements, user journey). Phase 2 (architecture, ERD, folder structure).
- **Current:** Phase 3, development environment setup. Step 1: make PostgreSQL reachable from the terminal.
- **Pending:** Phases 4 to 11.

## Phases

| # | Phase | Status |
|---|-------|--------|
| 1 | Requirements and user journey | Done |
| 2 | Architecture, page structure, database design | Done |
| 3 | Django project setup and PostgreSQL | In progress |
| 4 | Homepage and shared layout | Pending |
| 5 | Together for Good landing page and programme management | Pending |
| 6 | Volunteer registration | Pending |
| 7 | Events, calendar, RSVP | Pending |
| 8 | Contributions | Pending |
| 9 | Admin configuration | Pending |
| 10 | Testing, security, responsiveness | Pending |
| 11 | Deployment on Render | Pending |

## Concepts learned

- Django project vs app
- Primary keys, foreign keys, one-to-many
- Many-to-many relationships and join tables
- `on_delete` rules (PROTECT, SET_NULL, CASCADE)
- Computed values vs stored values
- Environment variables for configuration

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

## Open items

- Original logo artwork (SVG or transparent PNG) still needed.
- Official mission text, programme content, volunteer categories, payment number and contribution target still needed.
