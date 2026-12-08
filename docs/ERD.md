# HomeGirls KE: Entity Relationship Diagram

Approved 2026-12-08. Renders in any Mermaid-capable Markdown viewer.

```mermaid
erDiagram
    Initiative ||--o{ Programme : has
    Initiative ||--o{ Contribution : receives
    Programme }o--o{ VolunteerApplication : "chosen in"
    VolunteerCategory ||--o{ VolunteerApplication : "categorised as"
    User ||--o{ Contribution : verifies
    Event ||--o{ EventRegistration : has

    SiteSettings {
        string organisation_name
        string email
        string phone
        string address
        string facebook_url
        string instagram_url
        string tiktok_url
        string x_url
        string linkedin_url
        string payment_number
        text payment_instructions
        decimal contribution_target "nullable"
        int calendar_default_year
    }
    ContactMessage {
        string name
        string email
        string subject
        text message
        bool is_read
        datetime submitted_at
    }
    Initiative {
        string name
        string slug
        text intro
        text purpose
        text objectives
        image hero_image
    }
    Programme {
        int initiative_id FK "PROTECT"
        string title
        string slug
        string summary
        text description
        text objectives
        text how_to_get_involved
        image cover_image
        string status "draft|published|archived"
        int display_order
        datetime created_at
        datetime updated_at
    }
    VolunteerCategory {
        string name
        bool is_active
        int display_order
    }
    VolunteerApplication {
        int category_id FK "SET_NULL, nullable"
        string full_name
        string email
        string phone
        text skills
        string availability
        text message
        string status "new|contacted|accepted|declined"
        datetime submitted_at
    }
    Contribution {
        int initiative_id FK "PROTECT"
        string contributor_name "optional, private"
        string phone "optional, private"
        decimal amount
        string reference
        date contributed_on
        string status "pending|verified|rejected"
        int verified_by FK "User, SET_NULL"
        datetime verified_at
    }
    Event {
        string title
        string slug
        text description
        datetime starts_at
        datetime ends_at
        string venue
        image poster
        bool is_published
        bool registration_open
        datetime registration_closes_at "nullable"
    }
    EventRegistration {
        int event_id FK "PROTECT"
        string full_name
        string email
        string phone
        text notes
        string status "pending|confirmed|cancelled"
        datetime submitted_at
    }
```

## Rules

- Every table has an automatic integer primary key `id` (not shown).
- `EventRegistration` has a unique constraint on `(event, email)`.
- `SiteSettings` is limited to one row.
- Public contribution total = sum of `amount` where `status = verified`.
- Event registration is open when `is_published` and `registration_open` are true and `registration_closes_at` is empty or in the future.
- Programme deletion is blocked in admin when related applications or contributions exist.
