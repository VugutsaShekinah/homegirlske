# 06 Events and Registration

## Learning objectives

- Explain how the year calendar is computed and rendered.
- Explain where the default year comes from and how visitors change it.
- Explain the registration open/closed logic end to end (model, form, template, admin).
- Explain duplicate prevention and the no-capacity decision.
- Explain the registration status workflow.

## 1. URLs

@include events/urls.py

| URL | View | Purpose |
|---|---|---|
| `/events/` | `CalendarView` | upcoming cards + 12-month grid for one year |
| `/events/?year=2028` | `CalendarView` | another year |
| `/events/past/` | `PastEventsView` | archive, 12 per page |
| `/events/<slug>/` | `EventDetailView` | details + registration form |
| `/events/<slug>/thank-you/` | `RegistrationThanksView` | confirmation |

Order matters: `past/` is declared before `<slug>/`, otherwise "past" would be treated as a slug.

## 2. The calendar view

@include events/views.py

### Choosing the year

`get_year()` reads `?year=` from the URL; if absent or not a number it falls back to `SiteSettings.calendar_default_year` (2027 now). Values are clamped to 2000–2100. Changing the default in future years is an admin edit, not a code change.

### Building the grid

```
events for the year  ──▶  by_day = {(month, day): [event, ...]}
                                  │
Python's calendar.Calendar(firstweekday=0)   (Monday first)
   .monthdayscalendar(year, m)  ──▶  [[0,0,1,2,3,4,5],[6,7,...],...]   (0 = padding)
                                  │
for each day number: {"day": d, "events": by_day.get((m, d), [])}
                                  │
months = [{"number", "name", "weeks", "count"}, ... x12]
```

Each event's `starts_at` is converted to Nairobi time with `astimezone(tz)` before taking the month and day, so an event at 01:00 Nairobi time on the 1st is not filed under the previous day (which it would be in UTC).

### The template

@include templates/events/calendar.html

Days with events become links to the first event that day, with a tooltip listing all; today gets an outline. The year links use `|unlocalize` so 2028 is not printed as "2,028" (thousand separators are on site-wide for currency).

## 3. Event detail and registration on one page

`EventDetailView` is a `FormView` that first loads the event in `dispatch()`. Unpublished events return 404 even if the slug is guessed. `get_form_kwargs` passes the event into the form so `clean()` can check it.

@include templates/events/detail.html

The right-hand card shows one of three states, all driven by model properties:

| State | Condition | Shown |
|---|---|---|
| open | `event.is_registration_open` | the form, plus the closing time if set |
| ended | `event.is_past` | "already taken place" |
| closed | otherwise | "currently closed" |

## 4. Open or closed: one rule, four places

The rule lives once, in `Event.is_registration_open`:

```
is_published AND registration_open AND NOT is_past AND (no deadline OR deadline > now)
```

It is used by:

1. the card badge (`includes/event_card.html`),
2. the detail page (which form or message to show),
3. `EventRegistrationForm.clean()` (rejects a POST even if someone keeps an old page open),
4. the admin list column "Status".

Because it is computed, nothing needs to run at the deadline. The moment the clock passes it, every page agrees.

> **No capacity, by decision.** There is no maximum, no waitlist and no automatic closing based on numbers. The count is shown to admins for planning only. The test `test_no_capacity_field` fails if anyone adds such a field.

## 5. Duplicate prevention

Two layers:

1. **Form**: `clean_email` lower-cases; `clean()` looks for an existing registration with the same event and email and reports "already registered" on the email field.
2. **Database**: `UniqueConstraint(event, email)`. If two identical requests arrive at the same instant, PostgreSQL rejects the second.

Case-insensitivity comes from normalising in the form; the constraint itself compares exact strings, which is why normalising before saving matters.

## 6. Registration statuses

| Status | Meaning | Counts in total? |
|---|---|---|
| pending | just submitted | yes |
| confirmed | staff confirmed attendance | yes |
| cancelled | staff cancelled (or attendee asked) | no |

Admins change status with the **Confirm** / **Cancel** actions (guide 07). `Event.active_registration_count` excludes cancelled.

## 7. Emails

On success the form sends a staff notification and an attendee confirmation (console backend in development). The subject line and body use `event.starts_at` formatted in Nairobi time.

## 8. Tests that pin the behaviour

From `events/tests.py`:

- model: no capacity field; `ends_at` default; the four-part open rule; past events closed; unique constraint; PROTECT on delete; count excludes cancelled.
- calendar: default year 2027; `?year=` override; admin change of default; event day marked and unpublished hidden; past page.
- registration: 404 for unpublished; success + emails + lower-casing; duplicate (case-insensitive) rejected; closed by switch; closed by deadline; 25 registrations accepted with no limit; honeypot; rate limit.
- admin: confirm/cancel actions; close registration action; delete blocked when registrations exist; total shown.

## Knowledge check

1. Why must `past/` come before `<slug>/` in `urls.py`?
2. An admin sets `registration_closes_at` to yesterday but leaves `registration_open` ticked. Can visitors register? Which code decides?
3. Why convert `starts_at` to Nairobi time before computing the calendar day?
4. Explain why there are two layers of duplicate prevention instead of one.
5. Where would you change the number of events on the "Upcoming" strip?

## Exercise

Add a "This week" section to the calendar page listing published events starting within the next 7 days. Implement it as a QuerySet method `this_week()` on `EventQuerySet`, add it to the context, render it, and write one test.

## Summary

- The calendar is pure Python (`calendar` module) plus a dictionary of event days; the year is a URL parameter with an admin-set default.
- `Event.is_registration_open` is the single source of truth and has no capacity component.
- Duplicates are blocked by the form (friendly) and the database (certain).
- Statuses are pending / confirmed / cancelled; cancelled does not count.
