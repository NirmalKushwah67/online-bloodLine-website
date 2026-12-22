# BloodLine+ — 5-Minute Viva Demo Script

## Preparation (Before Demo)
```powershell
# In .env (local): DEBUG=True, strong SECRET_KEY, ALLOWED_HOSTS=localhost,127.0.0.1
$env:SEED_ADMIN_PASSWORD = "<choose-local-admin-password>"
$env:SEED_DEMO_PASSWORD  = "<choose-local-demo-password>"
python manage.py migrate
python seed_data.py
python manage.py runserver 8001
```
Open http://127.0.0.1:8001/ in the browser.

### Seeded Local Demo Accounts
| Role | Username | Password Source | Linked / Details |
| :--- | :--- | :--- | :--- |
| Admin | `admin` | `SEED_ADMIN_PASSWORD` | Django Admin (`/admin/`) |
| Hospital Staff | `demo_hospital_indore` | `SEED_DEMO_PASSWORD` | Linked to `Indore Central Blood Bank (Demo)` |
| Donor (Eligible) | `demo_donor_indore` | `SEED_DEMO_PASSWORD` | `O-` (Female, donated 150 days ago) |
| Donor (Eligible) | `demo_donor_khargone` | `SEED_DEMO_PASSWORD` | `B+` (Male, donated 120 days ago) |
| Donor (Cooldown) | `demo_donor_mhow` | `SEED_DEMO_PASSWORD` | `A+` (Male, donated 30 days ago) |
| Requester 1 | `demo_requester_1` | `SEED_DEMO_PASSWORD` | Posted `EMERGENCY` `O+` request in Indore |
| Requester 2 | `demo_requester_2` | `SEED_DEMO_PASSWORD` | Posted `HIGH` `B+` request in Ujjain |

---

## Minute 1: Public Pages, Regional Focus & Privacy
1. Open **Home** (`/`) — highlight Indore & nearby cities scope, real DB counters (no fake numbers), and top urgent request preview card.
2. Open **Live Map** (`/map/`) — show Leaflet + OpenStreetMap fitted to the 7 target cities with `(Demo)` blood bank pins and escaped popups.
3. Open **Donor Search** (`/donors/search/`) — point out:
   - Separate **Availability** and **Eligibility** badges (`Eligible` listed before `Not eligible until <date>`).
   - No phone/email/address shown publicly.
   - Screening note: *"Final eligibility is decided by the hospital or blood bank after screening."*
4. Click **Blood Banks** (`/hospitals/blood-centers/`) — show `(Demo)` banks, total stock, **Last updated**, and **Call to confirm availability**.

## Minute 2: Donor Cooldown & Offer Submission
1. Log in as **`demo_donor_mhow`** (`A+`, donated 30 days ago):
   - Open the `EMERGENCY` `O+` request in Indore (`/requests/`).
   - Show that offering is blocked (incompatible group / cooldown gap).
2. Log out (`POST` + CSRF) and log in as **`demo_donor_indore`** (`O-`, universal red-cell donor, eligible — donated 150 days ago, `>= 120` days for `F`):
   - Open the `EMERGENCY` `O+` request. Show requester phone is **hidden** before acceptance.
   - Submit an offer message (*"Can reach Indore Central Blood Bank in 30 minutes."*).

## Minute 3: Requester Accept, Phone Reveal & Atomic Completion
1. Log out and log in as **`demo_requester_1`** (using username **or** email `requester1@bloodline.example`):
   - Open the `O+` request from **Dashboard** (`/users/dashboard/`).
   - Show the donor's offer message is visible, while the donor's **phone number is hidden** while status is `OFFERED`.
   - Click **Accept Offer** (`POST` + CSRF) -> donor's phone number now appears!
   - Click **Mark Completed** -> creates 1 `DonationRecord`, increments donor's `total_donations`, sets `last_donation_date` to today, and keeps the parent request `ACTIVE` (**Mark as Fulfilled** stays manual).

## Minute 4: Hospital Blood Stock Dashboard
1. Log out and log in as **`demo_hospital_indore`**:
   - Open **Blood Stock Dashboard** (`/hospitals/stock-dashboard/`).
   - Show all 8 blood groups for `Indore Central Blood Bank (Demo)`.
   - Briefly test entering `-1` -> rejected server-side.
   - Update `O+` units by `+1` and save -> click **View Public Page** to show updated unit count, **Last updated** timestamp, and **Call to confirm availability**.

## Minute 5: Admin Controls & Wrap-Up
1. Open **`/admin/`** as **`admin`**:
   - Show **Users** (how `HOSPITAL` accounts link via the `Hospital` field — blocked on public signup).
   - Show **Contact Messages** (submitted via `/contact/`).
   - Show **Donation Records** (the new record auto-created when `demo_requester_1` marked the offer completed).
2. Mention key limitations honestly (no email/SMS notifications yet, local `LocMemCache` rate limiting, ephemeral media on Vercel, manual stock updates).
