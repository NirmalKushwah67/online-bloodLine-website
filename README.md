# BloodLine+ — Online Blood Finder & Donation Management System

An emergency blood finder and blood donation management platform built with **Python**, **Django**, **HTML5**, **CSS3**, **Vanilla JavaScript**, and **Leaflet + OpenStreetMap**. Focused on **Indore and nearby cities**: Indore, Khargone, Mhow (Dr. Ambedkar Nagar), Pithampur, Dewas, Ujjain, and Dhar. Developed as an MCA Major Project.

---

## Implemented Features

- **Voluntary Donor Search & Eligibility (`donors`):**
  - Filter donors by blood group, target city dropdown, and **Available Donors Only** checkbox (`submitted=1` preserves unchecked state).
  - Keeps donor availability (`is_available`) separate from donation-gap eligibility (`is_eligible_by_gap`).
  - Uses a **90-day** minimum gap after `last_donation_date` for `M` and **120 days** for `F`, `O`, or blank, calculated with `timezone.localdate()` (`Asia/Kolkata`).
  - Displays **Eligible** or **Not eligible until `<date>`** and lists eligible donors first in search results, with the note: *"Final eligibility is decided by the hospital or blood bank after screening."*
  - Rejects donors under 18 years old and future `last_donation_date` values server-side. Saving the donor form does not overwrite `HOSPITAL` or `ADMIN` roles.
  - `DonorProfile` is **not** auto-created on user signup; users explicitly provide `blood_group`, `gender`, `city`, and an 18+ `date_of_birth` at `/donors/register/`.
- **Blood Requests & Offer Workflow (`blood_requests`):**
  - Logged-in users post requests with blood group, units required (`>= 1`), required date (past dates rejected server-side), hospital details, and urgency level.
  - Requests are ordered by clinical urgency (`EMERGENCY` -> `HIGH` -> `MEDIUM` -> `LOW`), then newest.
  - Donors can submit offers (`OFFERED`) only on `ACTIVE`, non-past requests, with a completed `DonorProfile` and a **red-cell compatible** ABO/Rh blood group (`core/constants.py`). New offers are blocked server-side during a donor's cooldown gap with a message showing the next eligible date.
  - Request owners manage offers via `POST` + CSRF with strict allowed transitions: `OFFERED -> ACCEPTED` or `DECLINED`, and `ACCEPTED -> COMPLETED`. Accepting or completing is blocked on `CANCELLED` requests, for incompatible donors, or if the donor is no longer eligible by gap.
  - Marking an offer `COMPLETED` runs inside `transaction.atomic()` with `select_for_update()` (locking both `RequestResponse` and `DonorProfile`), re-checks eligibility, and runs a conditional status update so it creates exactly **one** `DonationRecord`, increments `DonorProfile.total_donations` by `1`, and updates `last_donation_date` without double-counting.
  - **Mark as Fulfilled** stays manual because a single request may need multiple donors.
  - Donors see the status of their own offers on the request detail page and in the **My Donation Offers** section of their dashboard.
- **Hospitals, Blood Banks & Stock Inventory (`hospitals`):**
  - `/hospitals/`, `/hospitals/<id>/`, `/hospitals/blood-centers/`, and `/hospitals/api/json/` filter records to the 7 target cities (`core/constants.py`). Legacy out-of-region records remain in the database untouched.
  - Home (`/`), Donor Search (`/donors/search/`), and Blood Requests (`/requests/`) also filter displayed records and home counts to the 7 target cities without deleting existing records.
  - `BloodStock` stores unit counts per hospital and blood group (unique per pair). Public hospital and blood bank pages display stock counts with a **Last updated** timestamp and the note **"Call to confirm availability."**
  - **Blood Stock Dashboard (`/hospitals/stock-dashboard/`):** Linked `HOSPITAL` user accounts (linked by an admin via `users.User.hospital` in Django Admin) can view and update units for all 8 blood groups for their own linked hospital/blood bank only. Opening the dashboard does not create rows or alter `last_updated`; only saving valid changes writes to the database. Negative, decimal, blank, and non-numeric values are rejected server-side. Public registration remains blocked for `HOSPITAL`.
  - Includes [hospitals_template.csv](hospitals_template.csv) as a header template for real hospital/blood bank records.
- **Interactive Map (`core`, `static/js/map.js`):**
  - Leaflet 1.9.4 + OpenStreetMap fitted to the 7 target city coordinates around Indore (`22.7196, 75.8577`).
  - Escapes hospital fields with `escapeHtml()` before rendering marker popups.
  - Sets `SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'` so OpenStreetMap tile requests receive the origin referrer.
- **Contact Form (`core`):**
  - Saves submissions to `ContactMessage`, viewable in Django Admin (`is_resolved` toggleable; message fields read-only).
- **Accounts & Admin (`users`):**
  - Custom `users.User` model (`AbstractUser` subclass) with profile editing, dashboard, and Django Admin configuration across all apps.
  - Public registration allows only `DONOR` and `REQUESTER` roles (`ADMIN` and `HOSPITAL` are blocked server-side).
  - Profile picture uploads are validated by Django `ImageField`, max size 2 MB, extensions `.jpg`/`.jpeg`/`.png`/`.webp`, and Pillow image verification.

---

## Privacy & Security Controls

- **Donor Detail (`/donors/<id>/`):**
  - `date_of_birth` and `medical_notes`: visible only to the donor and `is_staff` admin.
  - `phone_number`, `email`, and `address`: visible only to the donor, `is_staff` admin, or a requester whose request has an `ACCEPTED` or `COMPLETED` offer from that donor.
- **Donor Search (`/donors/search/`) & Map API (`/hospitals/api/json/`):**
  - Do not expose donor phone numbers, emails, or addresses (the map API returns hospital/blood bank contact phones only).
- **Blood Requests (`/requests/` and `/requests/<id>/`):**
  - Anonymous visitors cannot see `patient_name`, `contact_name`, `contact_phone`, `address`, or `additional_notes`.
  - On `/requests/<id>/`, `blood_req.contact_phone` is visible only to the requester, `is_staff` admin, or a donor whose offer is `ACCEPTED` or `COMPLETED`.
  - Donor offer details (name and message) are visible only to the request owner, that responder, and `is_staff` admin.
  - A responder's phone number inside an offer card is visible only to the request owner after the offer is `ACCEPTED` or `COMPLETED`.
- **Auth, CSRF & Settings:**
  - `DEBUG` defaults to `False`. When `DEBUG=False`, a strong `SECRET_KEY` is required (raises `ImproperlyConfigured` if missing or prefixed with `django-insecure-`).
  - `ALLOWED_HOSTS` is read from the environment (comma-separated).
  - Production HTTPS settings (`SECURE_PROXY_SSL_HEADER`, `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_SECONDS=31536000`, `SECURE_CONTENT_TYPE_NOSNIFF`, `SESSION_COOKIE_HTTPONLY`) activate when `DEBUG=False`.
  - Registration runs Django's `AUTH_PASSWORD_VALIDATORS` (`validate_password()`) and renders all password validation errors on the form.
  - Login accepts username or unique case-insensitive email (ambiguous legacy duplicate emails ask for username) and validates `next` redirects via `url_has_allowed_host_and_scheme()`.
  - Registration and profile editing block duplicate emails case-insensitively at the form level.
  - Logout (`users:logout`) and state-changing blood request actions (`respond`, `update_status`, `update_response_status`) require `POST` and CSRF.
  - Cache-based IP rate limiting (`core/rate_limit.py`) applies to login (`5 / 5 min`), Django admin login (`/admin/login/`, `5 / 5 min`), registration (`5 / 15 min`), and contact (`5 / 15 min`), returning HTTP `429`. `X-Forwarded-For` is trusted only when running on Vercel (`IS_VERCEL`).
  - Registration hides internal exception details from users and logs them server-side.
  - `seed_data.py` refuses to run if `VERCEL` is set or `DEBUG=False`, requires `SEED_ADMIN_PASSWORD` from the environment to create an admin user, assigns random passwords to demo donors, and marks demo blood banks `(Demo)`.

---

## Technology Stack

- **Backend:** Python 3.10+ (tested locally on Python 3.13) & Django (`>=5.0,<6.1`)
- **Database:** SQLite (`db.sqlite3`) — Django's default database, zero extra database server needed.
- **Static Files:** WhiteNoise (`CompressedStaticFilesStorage`, `WHITENOISE_USE_FINDERS = True`)
- **Frontend:** Django Templates, Vanilla CSS3, Vanilla JavaScript (ES6+), Leaflet 1.9.4 + OpenStreetMap
- **Environment & Images:** `python-dotenv`, `Pillow`

---

## Setup & Installation (Windows + VS Code)

### 1. Open the Project in VS Code
Open VS Code, choose **File -> Open Folder...**, and select the project folder (`bloodline`). Then open a terminal in VS Code (**Terminal -> New Terminal**).

### 2. Create & Activate a Virtual Environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 4. Configure Environment Variables (`.env`)
Copy `.env.example` to `.env` and fill in your local values (never commit `.env` or `db.sqlite3` to Git):

```env
DEBUG=True
SECRET_KEY=<generate-a-long-random-secret-key>
ALLOWED_HOSTS=localhost,127.0.0.1
```

Generate a random secret key anytime with:
```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 5. Run Migrations & Create an Admin Account
```powershell
python manage.py migrate
python manage.py createsuperuser
```

### 6. Optional Local Demo Data
To populate local `(Demo)` sample records (1 admin, 1 linked `HOSPITAL` user, 3 donors with different blood groups & DOBs, 2 requesters, 2 active requests, and 5 `(Demo)` blood banks with sample stock — never runs when `DEBUG=False` or `VERCEL` is set):
```powershell
$env:SEED_ADMIN_PASSWORD = "<choose-local-admin-password>"
$env:SEED_DEMO_PASSWORD  = "<choose-local-demo-password>"
python seed_data.py
```
If those environment variables are not set, `seed_data.py` generates random passwords and prints only the usernames and password source (never the password values).

### 7. Collect Static Files & Run Server
```powershell
python manage.py collectstatic --noinput
python manage.py runserver
```

- App: `http://127.0.0.1:8000/` (use `python manage.py runserver 8001` if port `8000` is busy)
- Admin Panel: `http://127.0.0.1:8000/admin/`

---

## Deployment Note

Vercel deployment is a demo; its data is temporary.

When `VERCEL` is set, `config/settings.py` stores SQLite at `/tmp/db.sqlite3` and `config/wsgi.py` automatically runs migrations (and seeds `(Demo)` data only when `DEMO_MODE=True`). Locally, `db.sqlite3` in the project folder is used unchanged.

---

## Running Tests

Run the Django test suite (`core/tests.py`, `blood_requests/tests.py`, `donors/tests.py`, `hospitals/tests.py` — 56 tests total):
```powershell
python manage.py test
```

Run Django deployment checks with `DEBUG=False` and a strong `SECRET_KEY`:
```powershell
python manage.py check --deploy
```

---

## Project Structure

```text
bloodline/
├── manage.py
├── requirements.txt
├── vercel.json
├── .env.example
├── .gitignore
├── README.md
├── seed_data.py
├── hospitals_template.csv
├── config/             # Settings, root URLs, WSGI/ASGI entrypoints
├── core/               # Home, about, contact, map, constants, validators, rate limiter, tests
├── users/              # Custom User model, auth, dashboard, profile
├── donors/             # DonorProfile, eligibility rules, DonationRecord, search, tests
├── blood_requests/     # BloodRequest, RequestResponse workflow, atomic completion, tests
├── hospitals/          # Hospital directory, blood banks, BloodStock, map JSON API
├── templates/          # Django HTML templates
├── static/             # CSS stylesheets and Vanilla JS (including Leaflet map logic)
├── docs/               # Report diagrams, use cases, testing table, demo script, viva notes
└── media/              # Local media uploads (gitignored)
```

---

## Project Report Material (`docs/`)

- [docs/er_diagram.md](docs/er_diagram.md) — Mermaid ER diagram of all 8 models.
- [docs/flowcharts.md](docs/flowcharts.md) — Registration/login, posting a request, and offer/accept/complete flowcharts.
- [docs/use_cases.md](docs/use_cases.md) — Actors and use cases matrix.
- [docs/testing.md](docs/testing.md) — Table of all 56 automated tests and latest run result.
- [docs/demo_script.md](docs/demo_script.md) — 5-minute step-by-step viva demo script with seeded usernames.
- [docs/viva_notes.md](docs/viva_notes.md) — 15 viva questions and short code-grounded answers.

---

## Limitations

- **No email or SMS notifications:** Offers, acceptances, declines, completions, and contact form submissions do not trigger emails, SMS, or push notifications.
- **Per-instance rate limiting:** `CACHES` is not configured, so Django uses `LocMemCache`. Rate-limit counters reset on restarts and are not shared across multiple serverless instances.
- **Ephemeral media storage on Vercel:** `STORAGES['default']` uses local `FileSystemStorage` (`MEDIA_ROOT`), so uploaded `profile_picture` and `Hospital.image` files do not persist on Vercel.
- **Manual blood stock updates:** `BloodStock` levels are updated manually by linked `HOSPITAL` users (via `/hospitals/stock-dashboard/`) or admins (in Django Admin); there is no live hospital ERP/e-RaktKosh integration.
- **No CSV import command yet:** `hospitals_template.csv` provides the header schema, but there is no Django management command to bulk-import rows from it.
- **Incomplete UI hooks:** `blood_centers_view` supports `?city=`, but `templates/hospitals/centers.html` has no city filter form; `DonationRecordForm` is defined but unused.
- **Placeholder contact details:** Email addresses (`support@bloodline.example`, `help@bloodline.example`) are labeled as **Sample**, not real contact channels.
- **Email uniqueness at form level only:** Existing local data may contain legacy duplicate emails, so uniqueness is enforced in `UserRegistrationForm` and `UserProfileForm` rather than a DB `UNIQUE` constraint to avoid deleting data.

---

## Future Scope

- Integrate persistent cloud media storage (e.g., Cloudinary or Cloudflare R2 / S3) for uploaded images.
- Configure a shared Redis cache (e.g., Upstash) for distributed rate limiting on serverless deployments.
- Add email/SMS notifications for new blood requests, donor offers, and offer status updates.
- Add a Django management command to validate and bulk-import hospitals/blood banks from `hospitals_template.csv`.
- Add donation logging UI using `DonationRecordForm`.
- Add city filtering UI to `/hospitals/blood-centers/`.
