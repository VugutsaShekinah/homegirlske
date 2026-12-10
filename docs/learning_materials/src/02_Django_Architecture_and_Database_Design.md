# 02 Django Architecture and Database Design

## Learning objectives

- Describe the responsibility of each of the five apps and how they depend on one another.
- Read the entity relationship diagram (ERD) and name every relationship.
- Explain primary keys, foreign keys, one-to-many and many-to-many relationships using HomeGirls KE examples.
- Explain each `on_delete` rule used and why it was chosen.
- Explain the difference between a value that is stored and a value that is computed.

## 1. Project structure

```
homegirlske/
├── config/                 settings.py, urls.py (root), wsgi.py
├── core/                   Home, About, Contact, SiteSettings, ContactMessage,
│                           shared form protection (forms.py, throttle.py)
├── initiatives/            Initiative, Programme
├── volunteers/             VolunteerCategory, VolunteerApplication
├── donations/              Contribution
├── events/                 Event, EventRegistration, calendar
├── templates/              base.html, includes/, <app>/ page templates
├── static/                 css/brand.css, js/main.js, img/
├── docs/                   trackers, guides, this PDF's source
├── build.sh, render.yaml   deployment
└── manage.py
```

Each app folder has the same shape:

| File | Purpose |
|---|---|
| `models.py` | database tables as Python classes |
| `migrations/` | history of table changes |
| `admin.py` | how the tables appear in Django Admin |
| `urls.py` | URL patterns for this app |
| `views.py` | code that handles a request and returns a response |
| `forms.py` | public forms (where the app has one) |
| `tests.py` or `tests/` | automated tests |

## 2. How the apps depend on each other

```
                 ┌──────────────┐
                 │     core     │  SiteSettings, ContactMessage,
                 │              │  SpamProtectedForm, throttle
                 └──────┬───────┘
          used by every app for form protection and site settings
                        │
      ┌─────────────────┼──────────────────┐
      ▼                 ▼                  ▼
┌───────────┐    ┌─────────────┐    ┌────────────┐
│initiatives│◀───│ volunteers  │    │   events   │
│Initiative │ M2M│Application  │    │Event       │
│Programme  │    │Category     │    │Registration│
└─────┬─────┘    └─────────────┘    └────────────┘
      │ FK
      ▼
┌───────────┐
│ donations │
│Contribution│
└───────────┘
```

Arrows point from the app that holds the reference to the app it references. `events` depends on nothing but `core`, which is why it could be lifted into another project almost unchanged.

Why five apps and not seven (the original proposal had `content` and `contact` as well): an app with one tiny model and one page is overhead without benefit. Contact and About fit naturally in `core`.

## 3. The ERD

```
┌──────────────┐        ┌─────────────────┐        ┌──────────────────────┐
│ Initiative   │1     * │ Programme       │*     * │ VolunteerApplication │
│──────────────│────────│─────────────────│────────│──────────────────────│
│ id (PK)      │        │ id (PK)         │  M2M   │ id (PK)              │
│ name, slug   │        │ initiative_id FK│        │ full_name, email     │
│ intro        │        │ title, slug     │        │ phone, skills        │
│ purpose      │        │ summary         │        │ availability, message│
│ objectives   │        │ description     │        │ category_id FK (null)│
│ hero_image   │        │ objectives      │        │ status, admin_notes  │
│ is_active    │        │ how_to_get_inv. │        │ submitted_at         │
└──────┬───────┘        │ cover_image     │        └──────────┬───────────┘
       │1               │ status          │                   │*
       │                │ display_order   │                   │
       │*               └─────────────────┘                   │1
┌──────┴───────┐                                     ┌────────┴──────────┐
│ Contribution │                                     │ VolunteerCategory │
│──────────────│                                     │───────────────────│
│ id (PK)      │                                     │ id (PK)           │
│ initiative FK│                                     │ name, description │
│ amount       │                                     │ is_active, order  │
│ reference    │                                     └───────────────────┘
│ contributed_on│
│ status       │        ┌──────────────┐1      * ┌───────────────────┐
│ verified_by FK (User, null)          │─────────│ EventRegistration │
│ verified_at  │        │ Event        │         │───────────────────│
│ contributor_name/phone (private)     │         │ id (PK)           │
└──────────────┘        │ id (PK)      │         │ event_id FK       │
                        │ title, slug  │         │ full_name, email  │
┌──────────────┐        │ description  │         │ phone, notes      │
│ SiteSettings │ (1 row)│ starts_at    │         │ status            │
│──────────────│        │ ends_at      │         │ submitted_at      │
│ org name     │        │ venue, poster│         │ UNIQUE(event,email)│
│ contact info │        │ is_published │         └───────────────────┘
│ social urls  │        │ registration_open
│ payment info │        │ registration_closes_at
│ contribution_target   │ extra_info   │        ┌────────────────┐
│ calendar_default_year │              │        │ ContactMessage │
└──────────────┘        └──────────────┘        │ name, email,   │
                                                │ subject, msg   │
                                                └────────────────┘
```

Legend: `1 ──── *` one-to-many, `* ──── *` many-to-many, `FK` foreign key, `PK` primary key.

## 4. Keys and relationships, with project examples

### Primary key

Every table gets an automatic integer `id`. `Programme` number 3 is always number 3, even if its title changes. URLs use the `slug` instead of the id because `/together-for-good/programmes/girls-mentorship/` is friendlier than `/programmes/3/`.

### Foreign key = one-to-many

`Programme.initiative` stores the id of one Initiative. Many programmes can store the same initiative id. From the other side, `initiative.programmes.all()` lists them (the `related_name`).

Other one-to-many links: `EventRegistration.event`, `Contribution.initiative`, `VolunteerApplication.category`, `Contribution.verified_by` (to Django's built-in `User`).

### Many-to-many

A volunteer may be interested in several programmes, and a programme attracts many volunteers. Neither side can hold a single id, so Django creates a hidden join table:

```
volunteers_volunteerapplication_programmes
  id | volunteerapplication_id | programme_id
   1 |          42             |      3
   2 |          42             |      7        <- application 42 chose 3 and 7
   3 |          43             |      3
```

In code: `application.programmes.add(prog)` / `application.programmes.all()` / `programme.volunteer_applications.count()`.

### Why `VolunteerApplication.programmes` is M2M but `EventRegistration.event` is a FK

A registration is always for exactly one event. An application can be for several programmes. Choose the relationship that matches reality, not the one that is easiest to code.

## 5. `on_delete`: what happens when the referenced row disappears

| Link | Rule | Effect |
|---|---|---|
| Programme → Initiative | PROTECT | cannot delete the initiative while programmes exist |
| Contribution → Initiative | PROTECT | money records can never be orphaned |
| EventRegistration → Event | PROTECT | an event with registrations cannot be deleted; unpublish it |
| VolunteerApplication → VolunteerCategory | SET_NULL | deleting a category blanks that field but keeps the application |
| Contribution → verified_by (User) | SET_NULL | a staff member leaving does not erase who-verified-what history… the record stays, the reference becomes empty |
| Application ↔ Programme (M2M) | automatic | join rows are removed; the application survives |

Programmes with applications are additionally blocked from deletion inside the admin (guide 07), because the M2M alone would not stop it. The agreed policy is **archive, never delete**.

> Rule of thumb: PROTECT when the child row would lose its meaning without the parent (a registration without its event is nonsense). SET_NULL when the link is informational (which category? we can live without knowing). CASCADE (delete children too) is deliberately not used anywhere, because every child here is a record of a real person or payment.

## 6. Stored versus computed

Some facts could be stored as columns but are computed instead:

| Fact | How it is obtained | Why not store it |
|---|---|---|
| Is registration open? | `Event.is_registration_open` property checks published, switch, deadline, end time | would go stale the moment the deadline passes |
| Verified contribution total | `Contribution.objects.verified_total()` sums verified rows | would drift from the real rows after every edit |
| Registration count | `event.registrations.exclude(status="cancelled").count()` | same |
| Programme slug | generated once on first save, then stored | needs to be stable because it is in URLs |

Compute anything derivable; store only facts that were entered.

## 7. Decisions recorded in the design

- **No event capacity.** HomeGirls KE decided registration stays open to everyone; the count is tracked for planning only. There is no field, no waitlist, and a test asserts that no such field exists.
- **SiteSettings is a singleton.** One row, enforced in code (guide 04).
- **Donor privacy.** Contributor name and phone are stored for verification but never rendered publicly.
- **Calendar default year** lives in SiteSettings (2027 initially), so no code change is needed in 2028.

## Knowledge check

1. Which app would you create for a photo gallery, and which existing app's structure would you copy?
2. A volunteer application is linked to three programmes. One programme is archived, one is deleted (it had no applications), and the category is deleted. Describe the application afterwards.
3. Why is `EventRegistration.event` PROTECT rather than CASCADE?
4. What would break if `is_registration_open` were a stored boolean column?
5. Draw the join table rows for an applicant who selected programmes 2 and 5.

## Exercise

In `manage.py shell`, create an initiative, two programmes and one application linked to both, then run `print(application.programmes.all().query)` and read the SQL Django generated. Identify the join table in it.

## Summary

- Five apps with one responsibility each; `core` provides shared pieces.
- FK = one-to-many; M2M = join table; both chosen to match reality.
- PROTECT and SET_NULL everywhere; CASCADE nowhere, because every child record is a real person or payment.
- Compute derivable facts; store entered facts.
