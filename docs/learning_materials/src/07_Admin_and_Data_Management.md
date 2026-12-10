# 07 Admin and Data Management

## Learning objectives

- Explain what Django Admin is and why it is the content management system here.
- Read a `ModelAdmin` and explain `list_display`, `list_filter`, `list_editable`, `search_fields`, `readonly_fields`, `fieldsets`, `inlines`, `actions`.
- Explain how deletion protection works in the admin.
- Explain how contribution verification records who verified and when.
- Explain the singleton admin for SiteSettings.
- Describe the daily admin workflows (also in `docs/ADMIN_GUIDE.md`).

## 1. What the admin is

Django Admin is a generated website for staff, built from the models. It appears at `/admin/`, requires a user with `is_staff`, and is the only login on the whole site. Every register call in an `admin.py` adds a section. The project customises each section so that staff see the right columns, can filter, and can perform bulk actions.

```
/admin/
├── Core          Site settings (one record), Contact messages
├── Initiatives   Initiatives, Programmes
├── Volunteers    Volunteer categories, Volunteer applications
├── Donations     Contributions
├── Events        Events, Event registrations
└── Authentication  Users, Groups   (Django built-in)
```

## 2. The vocabulary of ModelAdmin

| Option | Effect | Example here |
|---|---|---|
| `list_display` | columns on the list page; may include methods | `EventAdmin` shows `registration_count` |
| `list_filter` | right-hand filter panel | programme status, event published |
| `list_editable` | edit a column directly in the list | programme status and order |
| `search_fields` | search box | name, email, phone |
| `readonly_fields` | shown but not editable | applicant details |
| `fieldsets` | group fields on the edit page | "Contributor (private)" |
| `prepopulated_fields` | JavaScript fills slug from title | all slugs |
| `inlines` | edit child rows on the parent page | registrations under an event |
| `actions` | bulk operations from a dropdown | publish, verify, confirm |
| `has_add_permission` / `has_delete_permission` | hide buttons / refuse | no manual applications |
| `save_model` | hook before saving from the edit page | verification stamping |
| `get_deleted_objects` | hook into the delete confirmation | programme protection |

## 3. core: the singleton and messages

@include core/admin.py

`SiteSettingsAdmin.changelist_view` redirects the list page straight to the edit form of row 1, so staff never see a list with an "Add" button. `has_add_permission` only allows adding when no row exists yet; `has_delete_permission` is always False.

`ContactMessageAdmin` is read-only apart from `is_read`, with a bulk "Mark read" action, and no Add button: messages only come from the public form.

## 4. initiatives: publish, archive, protect

@include initiatives/admin.py

### Actions

`publish`, `unpublish` and `archive` are one-line `queryset.update(...)` calls exposed in the actions dropdown. The same change is possible per row via `list_editable`.

### Deletion protection

Django's delete confirmation page (both the single-object one and the bulk "Delete selected") calls `get_deleted_objects()`. Anything placed in the returned `protected` list makes Django render a "cannot delete" explanation instead of a confirmation button. The override adds every programme that has volunteer applications, with a message telling staff to archive instead. `delete_model` and `delete_queryset` are second lines of defence.

For events the same protection comes for free: `EventRegistration.event` uses `on_delete=PROTECT`, and Django lists protected children automatically.

### Inline programmes

`ProgrammeInline` shows a compact table of programmes on the initiative page, with a link to each full edit form.

## 5. volunteers: review without editing applicant data

@include volunteers/admin.py

Applicant-entered fields are `readonly_fields`; staff change only `status` and `admin_notes`, and can link programmes with the dual-list `filter_horizontal` widget. `list_filter` includes `programmes`, so "show me everyone interested in Mentorship" is one click. Three status actions cover the usual pipeline.

## 6. donations: verification with an audit trail

@include donations/admin.py

Two paths lead to "verified", and both record who and when:

1. **Action**: select rows, choose "Verify selected contributions". Each row goes through `Contribution.mark_verified(request.user)`.
2. **Edit page**: change the status field to Verified and save. `save_model` notices the transition and stamps `verified_by` / `verified_at`. If the status is changed away from Verified, both are cleared.

`verified_by` and `verified_at` are read-only on the form (`editable=False` on the model) so the audit trail cannot be hand-edited. Contributor name and phone sit in a fieldset labelled private.

## 7. events: registrations in context

@include events/admin.py

- The list shows a computed **Registrations** column (excluding cancelled) and a **Status** column from `registration_status_label`.
- `list_editable` lets staff flip Published and Registration open directly in the list.
- Four actions: publish, unpublish, close registration, open registration.
- `RegistrationInline` lists registrations on the event page (read-only details, editable status).
- `EventRegistrationAdmin` has Confirm and Cancel actions and no Add button.

## 8. Staff accounts and permissions

- `createsuperuser` makes the first account with all permissions.
- For further staff, create a User in the admin, tick **Staff status**, and either tick Superuser or assign specific permissions (for example only Events and Event registrations). Permissions are per model: add, change, delete, view.
- Passwords must be at least 10 characters and not common (validators in settings).
- One account per person. Never share logins; the verification audit trail depends on it.

## 9. Tests that cover the admin

- Programme: create and publish through the admin form; single and bulk delete refused when applications exist, allowed otherwise.
- Volunteer: list shows applicants; status action works.
- Contribution: verify action and edit-page verification both stamp the user.
- Event: confirm/cancel, close registration, delete blocked with registrations, count column.
- Core: `/admin/` redirects anonymous visitors to the login page.

## Troubleshooting

| Symptom | Cause |
|---|---|
| "Please correct the error below" with no visible error | a required field is in `readonly_fields` for a new object; add objects via the form instead, or allow adding |
| Delete button missing on a programme | it has applications; archive it |
| Status changed to Verified but `verified_by` empty | row saved outside the admin (e.g. shell) without `mark_verified()` |
| Can't see a model section | user lacks that model's permissions |

## Knowledge check

1. What does `list_editable` require that `list_display` does not? (Hint: the first column is a link.)
2. Why are applicant fields read-only rather than hidden?
3. Describe the two routes to a verified contribution and what each records.
4. Why does the event delete page refuse without any custom code, while programmes need `get_deleted_objects`?
5. How would you give a volunteer coordinator access only to volunteer applications?

## Exercise

Add an admin action "Export selected as CSV" to `VolunteerApplicationAdmin` that returns an `HttpResponse` with `Content-Type: text/csv` containing name, email, phone, programmes and status. Write a test that calls it and checks the first line of the response.

## Summary

- Django Admin is the CMS; every section is configured in its app's `admin.py`.
- Actions handle bulk publish/verify/confirm; `list_editable` handles quick single edits.
- Deletion is refused wherever history exists; archiving is the policy.
- Verification is auditable and cannot be hand-edited.
