# BloodLine+ — Actors & Use Cases

## Actors
1. **Anonymous Visitor** — Unauthenticated user browsing public listings.
2. **Donor** — Registered user with a completed `DonorProfile` (blood group, gender, city, and 18+ date of birth).
3. **Requester** — Registered user who posts and manages emergency blood requests.
4. **Hospital / Blood Bank Staff (`HOSPITAL`)** — Admin-created account linked to one `Hospital` record (`User.hospital`).
5. **Admin (`is_staff` / `is_superuser`)** — Platform administrator using Django Admin (`/admin/`).

---

## Use Case Matrix

| Actor | Use Case | Route / Interface | Access Rules |
| :--- | :--- | :--- | :--- |
| Anonymous Visitor | View Home page & live DB counts (7 target cities) | `/` | Public; patient names hidden |
| Anonymous Visitor | Search donors by blood group, city, availability | `/donors/search/` | Public; no phone, email, address, DOB, or medical notes |
| Anonymous Visitor | View donor public summary & eligibility | `/donors/<id>/` | Public; contact & private fields hidden |
| Anonymous Visitor | Browse active requests & urgency order | `/requests/` | Public; patient & contact fields hidden |
| Anonymous Visitor | Browse hospitals, blood banks & stock (`Last updated`, `Call to confirm availability`) | `/hospitals/`, `/hospitals/<id>/`, `/hospitals/blood-centers/` | Public; filtered to 7 target cities |
| Anonymous Visitor | View interactive Leaflet map | `/map/`, `/hospitals/api/json/` | Public; hospital pins only, escaped popups |
| Anonymous Visitor | Submit contact inquiry | `/contact/` | Public; saved to `ContactMessage`, rate-limited (`5 / 15 min`) |
| Anonymous Visitor | Register as `DONOR` or `REQUESTER` | `/users/register/` | Public; `ADMIN`/`HOSPITAL` blocked; 18+ DOB, unique email, password validators |
| Anonymous Visitor | Log in with username or unique email | `/users/login/` | Public; rate-limited (`5 / 5 min`), `next` URL validated |
| Donor | Complete / update donor profile | `/donors/register/` | `@login_required`; requires blood group, gender, city, 18+ DOB; rejects future `last_donation_date` |
| Donor | Toggle donation availability | `/donors/toggle-availability/` | `@login_required`, `POST` + CSRF |
| Donor | Submit / edit offer message (while `OFFERED`) | `/requests/<id>/respond/` | `@login_required`, `POST` + CSRF; requires completed profile, compatible group, eligible gap, `ACTIVE` non-past request |
| Donor | Track own offer statuses & view requester phone once accepted/completed | `/requests/<id>/`, `/users/dashboard/` | Own offers only |
| Donor | View own DOB, medical notes, phone, email, address | `/donors/<id>/` | Owner (or admin) only |
| Requester | Post emergency blood request | `/requests/create/` | `@login_required`; `units >= 1`, `required_date >= today`, target city |
| Requester | View offers on own request | `/requests/<id>/` | Request owner (or admin) only |
| Requester | Accept or decline `OFFERED` offers | `/requests/<id>/responses/<rid>/status/<status>/` | Owner only, `POST` + CSRF; blocks cancelled requests & ineligible/incompatible donors |
| Requester | Mark `ACCEPTED` offer as `COMPLETED` | `/requests/<id>/responses/<rid>/status/COMPLETED/` | Owner only, `POST` + CSRF; atomic single `DonationRecord` + eligibility re-check |
| Requester | View donor phone/email/address after accepting or completing an offer | `/requests/<id>/`, `/donors/<id>/` | `ACCEPTED` or `COMPLETED` offer required |
| Requester | Manually mark request `FULFILLED`, `CANCELLED`, or `ACTIVE` | `/requests/<id>/status/<status>/` | Request owner or `is_staff`, `POST` + CSRF |
| Requester | Manage own posted requests | `/requests/my-requests/`, `/users/dashboard/` | `@login_required` |
| Hospital Staff | View and update units for all 8 blood groups for linked facility | `/hospitals/stock-dashboard/` | `user_type == 'HOSPITAL'`; read-only `GET`, validates whole numbers `>= 0` on `POST`, own `User.hospital` only |
| Admin | Create `HOSPITAL` users and link `User.hospital` | `/admin/users/user/` | Staff/superuser; `/admin/login/` rate-limited (`5 / 5 min`) |
| Admin | Manage hospitals, blood banks, and `BloodStock` | `/admin/hospitals/` | Staff/superuser |
| Admin | Review & resolve contact form submissions | `/admin/core/contactmessage/` | Staff/superuser; message fields read-only |
| Admin | View donor private fields & manage requests/records | `/admin/`, `/donors/<id>/`, `/requests/<id>/` | `is_staff` |
| Any Authenticated User | Edit own profile (2 MB JPG/PNG/WebP upload, unique email) & log out | `/users/profile/`, `/users/logout/` | `@login_required`; logout is `POST` + CSRF |
