# 03 Homepage and Templates

## Learning objectives

- Explain template inheritance: how `base.html` and page templates fit together.
- Explain how data gets from a view into a template (context) and how `site` is available everywhere (context processor).
- Read Django template syntax: `{{ variable }}`, `{% tag %}`, filters, `{% url %}`, `{% static %}`, `{% include %}`.
- Explain how the brand colours are applied once and inherited by every Bootstrap component.
- Describe the homepage structure and why it is deliberately short.

## 1. Template inheritance

```
templates/base.html                   <-- header, nav, footer, <head> with CSS
    │   {% block content %}{% endblock %}
    │
    ├── core/home.html                {% extends "base.html" %} fills the block
    ├── core/about.html
    ├── initiatives/landing.html
    ├── events/calendar.html
    └── ...                           18 page templates in total

templates/includes/                   reusable fragments pulled in with {% include %}
    form.html                         renders any protected form with Bootstrap markup
    programme_card.html               one programme card
    event_card.html                   one event card
    social_links.html                 footer / contact icons
```

A page template contains only what is unique to that page. Everything shared lives once in `base.html`. Change the navbar there and every page changes.

### base.html

@include templates/base.html

Points to notice:

- `{% load static %}` enables `{% static 'img/logo.png' %}`, which produces the correct URL in development and the hashed URL in production.
- `{% url 'events:calendar' %}` asks Django for the URL by *name*. If the path ever changes in `urls.py`, every link updates automatically. `events:` is the app namespace.
- `request.resolver_match.namespace` tells us which app handled the current page, used to highlight the active nav item.
- `{% if messages %}` renders Django's flash messages as Bootstrap alerts.
- The footer reads `site.email`, `site.phone` and so on. `site` is not passed by any view; see the next section.

## 2. Where `site` comes from: context processors

@include core/context_processors.py

A context processor is a function that runs for every template render and adds variables. It is registered in `settings.py` under `TEMPLATES > OPTIONS > context_processors`. `SiteSettings.load()` is cached for five minutes, so this costs almost nothing.

## 3. The homepage view and template

@include core/views.py:1-30

`TemplateView` renders a template. `get_context_data` is where we add data: the active initiative, up to three published programmes, up to three upcoming events. The dictionary keys become template variable names.

@include templates/core/home.html

Structure, top to bottom:

1. **Hero**: the official tagline ("Good things happen when we come together.") as the `<h1>`, read from `site.tagline`; the first words of the organisation's story underneath; two buttons for the two primary pathways; the logo heart floating on the right. If an admin blanks the tagline the organisation name becomes the heading again, so the page never renders an empty `<h1>`.
2. **Two pathway cards**: Together for Good and Events. These are the most prominent elements by design.
3. **Who we are**: the official story and vision from `site.story` / `site.vision` with a link to About. Earlier this section borrowed the Together for Good intro; it now uses the organisation's own text.
4. **Programme highlights** and **Upcoming events**: only rendered if there is content (`{% if programmes %}`), so an empty database does not show empty sections.
5. **Call-to-action band**: volunteer or contribute.

> Placeholder text is wrapped in `<span class="placeholder-note">[...]</span>` and rendered in italic grey so it is obvious what still needs official content. Nothing about the organisation was invented. On 11 December 2026 HomeGirls KE supplied its tagline, story, vision, mission, objectives, email and Instagram/TikTok handles; those placeholders are gone and the real text lives in SiteSettings (guide 04).

### The About page

@include templates/core/about.html

`site.objective_list` (a model property, guide 04) turns the one-per-line `objectives` text into dictionaries, so the template is a plain `{% for %}` over numbered cards. `|stringformat:"02d"` pads the number to two digits ("01"). `aria-hidden="true"` on the decorative number and icon keeps screen readers from reading them twice.

### Social links with accessible names

@include templates/includes/social_links.html

The same include serves two layouts. The footer lists the networks as text links; Contact and About pass `show_labels=True` and get pill buttons with the network name and handle. Either way the `aria-label` says who, which network, which handle, and that the link opens a new tab, because an icon alone means nothing to a screen reader.

## 4. Template language cheat sheet

| Syntax | Example in this project | Meaning |
|---|---|---|
| `{{ x }}` | `{{ programme.title }}` | print a value (HTML-escaped automatically) |
| `{{ x\|filter }}` | `{{ event.starts_at\|date:"d M Y" }}` | transform a value |
| `{% if %}` | `{% if event.is_registration_open %}` | condition; properties are called without `()` |
| `{% for %}` | `{% for programme in programmes %}` | loop; `{% empty %}` runs when the list is empty |
| `{% url %}` | `{% url 'initiatives:programme_detail' slug=programme.slug %}` | reverse a named URL |
| `{% include %}` | `{% include "includes/event_card.html" %}` | insert a fragment; it sees the current variables |
| `{% static %}` | `{% static 'css/brand.css' %}` | URL of a static file |
| `{% csrf_token %}` | inside every `<form method="post">` | anti-forgery token (guide 05) |
| `\|linebreaks` | `{{ programme.description\|linebreaks }}` | turn newlines into paragraphs |
| `\|floatformat:"0g"` | `KES {{ verified_total\|floatformat:"0g" }}` | no decimals, thousands separator |
| `\|unlocalize` | `?year={{ next_year\|unlocalize }}` | stop a number being formatted as 2,027 |

## 5. Branding in CSS

The official logo was cropped from the supplied artwork and saved as `static/img/logo.png`; the heart alone became the favicon set. The colours live as CSS variables and are mapped onto Bootstrap's own variables, so buttons, links, focus rings and badges all turn magenta without touching Bootstrap:

@include static/css/brand.css:1-45

The rest of the file styles the project's own components: `.pathway-card`, `.card-programme`, `.month-card`, `.payment-box`, `.site-footer` and so on. Typography: Fredoka for headings (echoing the rounded logo lettering) and Nunito for body text, both loaded from Google Fonts in `base.html`.

Colour usage rules followed: cream and white for page backgrounds, rose/blush only for alternating sections and card placeholders, plum for headings and the footer, magenta for actions. Not every section is pink.

### Responsiveness

Bootstrap's grid does the heavy lifting: `col-md-6 col-lg-4` means full width on phones, two per row on tablets, three on desktops. The navbar collapses to a hamburger below 992px. Calendar months use `col-6 col-md-4 col-lg-3`. The logo shrinks on small screens via a media query.

### JavaScript

@include static/js/main.js

Two enhancements only: fade-in on scroll and closing the mobile menu after a tap. Both are optional; the site works with JavaScript disabled, including every form.

## 6. Shared form rendering

@include templates/includes/form.html

One include renders all four public forms. It outputs the CSRF token, the hidden anti-spam fields (`form_ts` and the honeypot `website`, which is pushed off-screen with CSS), then each visible field with Bootstrap classes. Multiple-checkbox fields (programmes) are rendered as a two-column grid.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `TemplateDoesNotExist` | wrong path; templates are addressed relative to `templates/`, e.g. `"core/home.html"` |
| `NoReverseMatch` | wrong URL name or missing namespace; check `app_name` in the app's `urls.py` |
| Styles not updating | hard-refresh (Ctrl+F5); in production re-run `collectstatic` |
| Logo missing | `STATICFILES_DIRS` must include `BASE_DIR / "static"` |

## Knowledge check

1. What happens to every page if you add a link in the `<footer>` of `base.html`?
2. Why is `site` available in `about.html` even though `AboutView` passes no context?
3. What is the difference between `{% url 'core:home' %}` and writing `/` directly, and why does it matter?
4. Where would you change the magenta to a different shade so that every button follows?
5. Why does `{% static %}` produce a different filename in production?

## Exercise

Add a new static page "FAQ": create `core/views.py` `FaqView(TemplateView)`, a URL named `core:faq`, a template extending `base.html`, and a footer link. Confirm it renders with the shared header and footer.

## Summary

- `base.html` holds everything shared; pages fill `{% block content %}`.
- Views pass data through context; the context processor adds `site` globally.
- Named URLs and `{% static %}` keep links correct everywhere.
- Brand colours are set once as CSS variables and flow through Bootstrap.
- Placeholders are visible and labelled; official content is never invented.
