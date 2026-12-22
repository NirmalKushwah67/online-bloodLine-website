# BloodLine+ — Entity-Relationship Diagram

Generated from the actual Django models in `users/models.py`, `donors/models.py`, `hospitals/models.py`, `blood_requests/models.py`, and `core/models.py`.

```mermaid
erDiagram
    USER ||--o| DONOR_PROFILE : "optional donor profile"
    DONOR_PROFILE ||--o{ DONATION_RECORD : "has donations"
    HOSPITAL ||--o{ USER : "linked staff_users"
    HOSPITAL ||--o{ BLOOD_STOCK : "tracks stock_levels"
    USER ||--o{ BLOOD_REQUEST : "posts blood_requests"
    BLOOD_REQUEST ||--o{ REQUEST_RESPONSE : "receives responses"
    USER ||--o{ REQUEST_RESPONSE : "submits request_responses"

    USER {
        bigint id PK
        string username UK
        string password
        string first_name
        string last_name
        string email
        string user_type "DONOR | REQUESTER | HOSPITAL | ADMIN"
        bigint hospital_id FK "nullable, SET_NULL"
        string phone_number "nullable"
        string blood_group "nullable"
        string city "nullable"
        text address "nullable"
        date date_of_birth "nullable"
        string profile_picture "nullable"
        boolean is_verified
        boolean is_staff
        boolean is_superuser
        datetime created_at
        datetime updated_at
    }

    DONOR_PROFILE {
        bigint id PK
        bigint user_id UK,FK "CASCADE"
        string blood_group
        string gender "M | F | O | blank"
        date date_of_birth "nullable"
        boolean is_available
        date last_donation_date "nullable"
        int total_donations
        string city "indexed"
        text address "nullable"
        decimal latitude "nullable"
        decimal longitude "nullable"
        text medical_notes "nullable"
        datetime created_at
        datetime updated_at
    }

    DONATION_RECORD {
        bigint id PK
        bigint donor_id FK "CASCADE"
        string hospital_name
        date donation_date
        int units_donated
        string status "COMPLETED | SCHEDULED | CANCELLED"
        text notes "nullable"
        datetime created_at
    }

    HOSPITAL {
        bigint id PK
        string name "indexed"
        string hospital_type "GOVERNMENT | PRIVATE | BLOOD_BANK | CLINIC"
        string city "indexed"
        string state
        text address
        string contact_phone
        string emergency_phone "nullable"
        string email "nullable"
        string website "nullable"
        decimal latitude "nullable"
        decimal longitude "nullable"
        boolean operates_24_7
        string image "nullable"
        datetime created_at
    }

    BLOOD_STOCK {
        bigint id PK
        bigint hospital_id FK "CASCADE, unique with blood_group"
        string blood_group "unique with hospital_id"
        int units_available
        datetime last_updated
    }

    BLOOD_REQUEST {
        bigint id PK
        bigint requester_id FK "CASCADE"
        string patient_name
        string blood_group "indexed"
        int units_required
        string hospital_name
        string city "indexed"
        text address
        decimal latitude "nullable"
        decimal longitude "nullable"
        string urgency "EMERGENCY | HIGH | MEDIUM | LOW"
        date required_date
        string contact_name
        string contact_phone
        text additional_notes "nullable"
        string status "PENDING | ACTIVE | FULFILLED | CANCELLED"
        datetime created_at
        datetime updated_at
    }

    REQUEST_RESPONSE {
        bigint id PK
        bigint blood_request_id FK "CASCADE, unique with donor_id"
        bigint donor_id FK "CASCADE, unique with blood_request_id"
        text message "nullable"
        string status "OFFERED | ACCEPTED | COMPLETED | DECLINED"
        datetime created_at
    }

    CONTACT_MESSAGE {
        bigint id PK
        string name
        string email
        string subject
        text message
        boolean is_resolved
        datetime created_at
    }
```

## Notes
- `USER.email` uniqueness is enforced in `UserRegistrationForm` and `UserProfileForm` (case-insensitive) rather than a database `UNIQUE` constraint so legacy duplicate emails are preserved without deleting data.
- `BLOOD_STOCK` enforces `unique_together = ('hospital', 'blood_group')` (one row per blood group per hospital).
- `REQUEST_RESPONSE` enforces `unique_together = ('blood_request', 'donor')` (one offer per donor per request).
- `DONOR_PROFILE` is **not** auto-created on user signup; users complete it explicitly at `/donors/register/`.
