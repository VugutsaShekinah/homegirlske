# HomeGirls KE: Administrator guide

Log in at `/admin/` with a staff account. Only staff accounts can log in; visitors never have accounts.

## First-time setup

1. **Site settings** (Core > Site settings): organisation name, tagline, email, phone, address,
   About Us text (story, vision, mission, objectives), social links, payment number, payment
   instructions, contribution target, calendar default year. There is exactly one settings record;
   the menu opens it directly. The official tagline, email, Instagram and TikTok links and the About
   Us text are already filled in. Objectives are one per line as `Title: description`; the About
   page numbers them and gives each an icon automatically. Social handles (for example
   `@HomeGirlsKE`) are read from the profile URL, so only the URL needs editing.
2. **Initiative** (Initiatives > Initiatives): edit "Together for Good". Replace every
   `[placeholder]` with official text. One objective per line.
3. **Volunteer categories** (Volunteers > Volunteer categories): rename or replace the placeholder
   categories. Untick "is active" to hide one from the form without losing history.

## Programmes

Initiatives > Programmes > Add. Fill title, summary (card text), description, objectives
(one per line), how to get involved, cover image. Leave slug blank to generate it.

- **Status**: Draft (hidden), Published (public), Archived (hidden, kept for history).
- **Display order**: lower numbers first.
- Publish/unpublish/archive several at once with the actions dropdown.
- A programme with volunteer applications **cannot be deleted**. Archive it instead.

## Volunteer applications

Volunteers > Volunteer applications. Applicant details are read-only. Filter by status,
category or programme. Change status (New, Contacted, Accepted, Declined) and add admin notes.
Applications cannot be created in the admin; they only come from the public form.

## Events

Events > Events > Add. Set start (and optionally end), venue, description, poster.

- **Published**: tick to show on the site.
- **Registration open**: untick to close registration manually.
- **Registration closes at**: optional automatic closing time.
- Registration also closes automatically once the event has ended.
- There is no capacity limit, by decision. The list shows the registration count for planning.
- An event with registrations cannot be deleted; unpublish it instead.

Events > Event registrations: review, then use actions to Confirm or Cancel. Cancelled
registrations do not count in the total.

## Contributions

Donations > Contributions > Add: amount, date, reference (M-Pesa code), initiative, optional
private contributor name/phone. Status starts as Pending.

- Select contributions and run **Verify**; the system records who verified and when.
- Only Verified contributions count towards the public total on the Contribute page.
- Contributor names and phones are never shown publicly.

## Contact messages

Core > Contact messages: read-only list; mark as read with the action.

## Calendar year

The Events page opens on the year set in Site settings > Calendar default year (2027 initially).
Change it there in future years. Visitors can always browse other years.
