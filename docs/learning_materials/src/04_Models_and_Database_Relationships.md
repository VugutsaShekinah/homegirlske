# 04 Models and Database Relationships

## Learning objectives

- Read every model in the project and explain what each field stores.
- Explain custom QuerySets (`published()`, `upcoming()`, `verified_total()`).
- Explain the singleton pattern used for `SiteSettings`.
- Explain how slugs are generated and kept unique.
- Explain computed properties on `Event` and why they replace stored columns.
- Run queries in the Django shell.

## 1. What a model is

A model is a Python class whose attributes are columns. Django creates the table from it (via migrations) and gives you a Python API for rows:

```
Programme.objects.create(title="Girls Mentorship", ...)   # INSERT
Programme.objects.filter(status="published")              # SELECT ... WHERE
programme.title = "New title"; programme.save()           # UPDATE
programme.initiative                                      # follows the FK (one query)
initiative.programmes.all()                               # reverse side of the FK
```

Table names are `<app>_<model>` in lower case: `initiatives_programme`, `events_eventregistration`.

## 2. core: SiteSettings and ContactMessage

@include core/models.py

### The singleton pattern

Three mechanisms together guarantee exactly one row:

1. `save()` forces `self.pk = 1`, so saving a "new" object overwrites row 1 instead of inserting row 2.
2. `delete()` is overridden to do nothing.
3. `load()` fetches row 1, creating it with defaults on first use, and caches it for 5 minutes. `save()` clears the cache so edits show immediately.

In the admin, `has_add_permission` returns False once the row exists, and the list page redirects straight to the edit form (guide 07).

`social_links` is a property that returns only the filled-in networks as `(label, url, icon, handle)` tuples, so templates do not need six `{% if %}`s. The handle (`@HomeGirlsKE`) is *derived* from the last segment of the profile URL by `handle_from_url`, not stored in a second field: one source of truth, nothing to keep in sync.

### Official content as model defaults

The tagline, email, Instagram and TikTok URLs and the four About Us fields (`story`, `vision`, `mission`, `objectives`) carry the organisation's official text as their `default=`. Why defaults rather than hard-coded template text?

- A fresh database (tests, a new Render deploy) gets the right content the moment `SiteSettings.load()` creates row 1.
- Admins can still change every word in the admin without a code release.
- `objectives` stays plain text (one `Title: description` per line) instead of a separate Objective table, because five short lines do not justify a model, a migration, an admin and a foreign key.

`objective_list` parses that text with `str.partition(":")`, which splits on the *first* colon only, so a description may itself contain a colon.

### Migration 0002: schema change plus data step

@include core/migrations/0002_official_identity_content.py

`AddField` with a default fills the new columns on existing rows automatically. `AlterField` changes only the *default* for future rows; it never touches existing data. That is why the migration ends with a `RunPython` step that fills the four pre-existing columns on the existing row, and only where they are still blank, so an admin's own edits are never overwritten. `migrations.RunPython.noop` as the reverse function means the migration can be rolled back without undoing the text.

## 3. initiatives: Initiative and Programme

@include initiatives/models.py

### Custom QuerySet

`ProgrammeQuerySet.published()` lets every view write `Programme.objects.published()` instead of repeating the filter. If the rule for "public" ever changes (say, a publish date), it changes in one place. `as_manager()` attaches it to `objects`.

### Status as `TextChoices`

`Programme.Status` defines the three allowed values with human labels. The database stores `"published"`; the admin shows "Published"; code compares with `Programme.Status.PUBLISHED` so typos are impossible.

### Slug generation

On first save, if `slug` is empty, it is built from the title with `slugify` ("Girls Mentorship" becomes `girls-mentorship`). The `while` loop appends `-2`, `-3`… if that slug already exists. Once stored, a slug never changes automatically, because it is part of public URLs.

### `objective_list`

Objectives are typed one per line in a text box. The property splits them into a list for the template to render as bullets. Simple for admins, no extra table.

### `has_related_records()`

Returns True when volunteer applications reference this programme. Used by the admin to refuse deletion and recommend archiving.

## 4. volunteers: VolunteerCategory and VolunteerApplication

@include volunteers/models.py

`programmes = ManyToManyField("initiatives.Programme", ...)`: the string form avoids a circular import between apps. `related_name="volunteer_applications"` is what `programme.volunteer_applications` uses.

`category` is a FK with `SET_NULL`: an application whose category is later deleted keeps everything else.

`availability` and `status` use `TextChoices` like `Programme.Status`.

> Personal data: `full_name`, `email`, `phone`, `skills`, `message` are only ever rendered inside Django Admin, which requires a staff login. No public view selects from this table except to count.

## 5. donations: Contribution

@include donations/models.py

- `verified_total()` is an aggregate: one SQL `SUM(amount) WHERE status='verified'`. `or 0` handles the empty case (SUM of nothing is NULL).
- `verified_by` references Django's `User` through `settings.AUTH_USER_MODEL` (the recommended way), `SET_NULL`, and `editable=False` so it cannot be hand-edited in the admin. It is filled by `mark_verified()` or the admin's `save_model`.
- `CheckConstraint(amount__gt=0)` is enforced by PostgreSQL itself, not just by forms.
- `contributor_name` and `contributor_phone` are marked private in their help text and never leave the admin.

## 6. events: Event and EventRegistration

@include events/models.py

### Queryset helpers

`published()`, `upcoming()` (ends in the future, soonest first) and `past()` (ended, most recent first). The calendar, homepage and archive all use these.

### `save()` conveniences

`ends_at` defaults to two hours after `starts_at`; the slug is generated like Programme's.

### Computed properties

`is_registration_open` is the single source of truth, checked by the form, the detail page and the badge on cards:

```
published?  AND  admin switch on?  AND  not ended?  AND  (no deadline OR deadline in future)
```

There is deliberately **no capacity check**. `active_registration_count` exists for planning and excludes cancelled registrations.

### The unique constraint

`UniqueConstraint(fields=["event", "email"])` makes PostgreSQL refuse a second registration with the same email for the same event. The form lower-cases emails first so `Ann@x.com` and `ann@x.com` are the same person. The form also checks before saving so the visitor sees a friendly message instead of a database error (guide 05).

## 7. Migrations

Each app's `migrations/0001_initial.py` was generated by `makemigrations` from these classes. Workflow when you change a model:

```
# 1. edit models.py
.\venv\Scripts\python.exe manage.py makemigrations
# 2. read the generated file in <app>/migrations/
.\venv\Scripts\python.exe manage.py migrate
# 3. run the tests
```

`makemigrations --check --dry-run` fails if a model change has no migration; it is part of the project checks.

## 8. Shell practice

```
.\venv\Scripts\python.exe manage.py shell
>>> from initiatives.models import Initiative, Programme
>>> tfg = Initiative.objects.get(slug="together-for-good")
>>> p = Programme.objects.create(initiative=tfg, title="Test Prog", summary="s", description="d")
>>> p.slug, p.status
('test-prog', 'draft')
>>> Programme.objects.published().count()
0
>>> p.status = Programme.Status.PUBLISHED; p.save()
>>> Programme.objects.published().count()
1
>>> print(Programme.objects.published().query)     # the SQL
>>> from donations.models import Contribution
>>> Contribution.objects.verified_total()
0
```

## Knowledge check

1. Why does `SiteSettings.save()` set `self.pk = 1` before calling the parent `save()`?
2. What SQL does `Contribution.objects.verified_total()` run?
3. Two programmes are both titled "Mentorship". What slugs do they get?
4. An event's `registration_open` is True and its deadline passed an hour ago. What does `is_registration_open` return, and did anything in the database change?
5. Why is `verified_by` declared with `editable=False`?

## Exercise

Add a `short_description` property to `Event` that returns the first 25 words of `description`, and use it in `includes/event_card.html`. No migration is needed; explain why.

## Summary

- Models define tables; custom QuerySets name the common filters.
- SiteSettings is a one-row table enforced in `save()`, `delete()` and `load()`.
- Slugs are generated once and kept unique.
- `Event.is_registration_open` is computed from four facts; nothing about capacity exists.
- Database constraints (unique registration, positive amount) back up the form validation.
