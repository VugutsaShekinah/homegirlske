# Personal learning tracker

Separate from PROGRESS.md on purpose: a feature being finished does not mean the concept is learned.

## Guides (docs/learning_materials/)

| # | Guide | Status | Covers |
|---|---|---|---|
| 01 | Project Foundation and Django Setup | written | venv, settings, env vars, PostgreSQL, psycopg quirk, git hygiene |
| 02 | Django Architecture and Database Design | written | project vs apps, the five apps, ERD, relationships, on_delete |
| 03 | Homepage and Templates | written | template inheritance, context processors, static files, Bootstrap, brand CSS |
| 04 | Models and Database Relationships | written | each model explained, querysets, singleton, slugs, computed properties |
| 05 | Forms and User Submissions | written | ModelForm, validation, honeypot/timing/rate limit, FormView, emails |
| 06 | Events and Registration | written | calendar algorithm, open/closed logic, unique constraint, no-capacity decision |
| 07 | Admin and Data Management | written | ModelAdmin, actions, inlines, deletion protection, verification tracking |
| 08 | Testing, Security and Deployment | written | TestCase, test client, what is tested, security settings, Render |

## Concepts explained so far

Project/app split; settings and environment variables; migrations; models and fields;
ForeignKey vs ManyToManyField; on_delete PROTECT/SET_NULL; custom QuerySet managers;
singleton pattern; slugs; computed properties vs stored fields; URL namespaces; class-based
views (TemplateView, FormView, DetailView, ListView); template inheritance and includes;
context processors; ModelForm and clean methods; CSRF; honeypot; signed timestamps; cache-based
rate limiting; admin actions, inlines, fieldsets, readonly fields, get_deleted_objects;
aggregation with Sum; timezone handling; the test client; override_settings; WhiteNoise;
gunicorn; DEBUG-dependent security settings.

## Exercises and knowledge checks

Each PDF ends with knowledge-check questions and one practical exercise. Answers are not
provided on purpose; try them against the running site.

## Needs deeper study (suggested)

- How Django's ORM turns `filter()` chains into SQL (use `print(qs.query)` in the shell).
- Why `USE_TZ=True` stores UTC and converts on display.
- How `signing.dumps/loads` prevents tampering (HMAC).
- Django's request/response cycle and middleware order.

## Practice ideas

- Add a "Gallery" app with an Image model and admin, following the pattern of `initiatives`.
- Done 2026-12-11: About page text moved into SiteSettings fields (see guide 04, section 2 and guide 03, section 3). Next practice idea: add a `founded_year` field the same way and use it in the footer.
- Write a test that proves an archived programme returns 404.
