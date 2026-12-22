# BloodLine+ — Viva Questions & Short Answers

1. **Why is this project built with Django instead of another framework?**
   Django provides built-in ORM migrations, authentication, CSRF protection, password validators, session security, and a customizable admin panel out of the box, keeping the architecture modular across 5 apps (`core`, `users`, `donors`, `hospitals`, `blood_requests`).

2. **How does the Blood Request -> Offer -> Complete flow work?**
   A requester posts an `ACTIVE` request (future `required_date`, `units >= 1`). Compatible, eligible donors submit a `RequestResponse` (`OFFERED`). Only the request owner can transition `OFFERED -> ACCEPTED | DECLINED` or `ACCEPTED -> COMPLETED` via `POST` + CSRF (`ALLOWED_RESPONSE_TRANSITIONS` in `blood_requests/views.py`).

3. **Why is "Mark as Fulfilled" manual instead of automatic?**
   A single blood request may require multiple units from more than one donor. Completing one donor's offer records that single donation while keeping the request `ACTIVE` until the requester manually marks it `FULFILLED`.

4. **How is the 90-day / 120-day donor eligibility rule implemented?**
   In `donors/models.py:DonorProfile`, `cooldown_days` returns `90` for `gender == 'M'` and `120` for `'F'`, `'O'`, or blank. `next_eligible_date` adds that gap to `last_donation_date`, and `is_eligible_by_gap` compares against `timezone.localdate()`. Eligible donors are listed first in search, and new offers or acceptances during the gap are blocked server-side.

5. **How does the red-cell compatibility check work?**
   `core/constants.py` defines `COMPATIBLE_DONOR_GROUPS` mapping each recipient blood group to valid ABO/Rh donor groups (e.g., `O-` can donate to all 8 groups; `AB+` can receive from all 8). `is_blood_group_compatible()` is checked on offer submission, acceptance, and completion.

6. **How do you prevent double-counting a completed donation or completing two donations in one gap?**
   Inside `transaction.atomic()`, `update_response_status_view` locks `RequestResponse` and `DonorProfile` with `select_for_update()`, re-checks `donor_profile.is_eligible_by_gap`, and runs a conditional `.filter(status='ACCEPTED').update(status='COMPLETED')`. Only if `updated == 1` does it create one `DonationRecord`, increment `total_donations` using `F('total_donations') + 1`, and update `last_donation_date`.

7. **How is donor and requester phone privacy protected?**
   - On `/requests/<id>/`, a donor's phone is shown only to the request owner once the offer is `ACCEPTED` or `COMPLETED`, and the requester's `contact_phone` is shown only to the owner, admin, or an `ACCEPTED`/`COMPLETED` donor.
   - On `/donors/<id>/`, donor phone/email/address are shown only to the donor, admin, or a requester with an `ACCEPTED`/`COMPLETED` offer from that donor (DOB and medical notes are owner/admin only).
   - Search and `/hospitals/api/json/` never expose donor contact details.

8. **How are `HOSPITAL` accounts created and restricted?**
   Public registration (`UserRegistrationForm`) blocks `ADMIN` and `HOSPITAL` roles and never exposes `User.hospital`. Only an admin can create a `HOSPITAL` account and link it to a facility in Django Admin. On `/hospitals/stock-dashboard/`, the view checks `request.user.user_type == 'HOSPITAL'` and updates only `request.user.hospital`, ignoring any tampered `hospital_id` in POST data.

9. **Why does opening the stock dashboard NOT create `BloodStock` rows?**
   `GET` requests should be side-effect-free. `stock_dashboard_view` reads existing rows on `GET` and only creates missing rows or saves changed `units_available` values on a valid `POST`, so `"Last updated"` changes only when data actually changes.

10. **Why are `DonorProfile` records no longer auto-created on signup?**
    Auto-creating profiles guessed defaults like `'O+'`, `'M'`, or `'City'`, which is unsafe for a blood matching app. Users must explicitly submit `/donors/register/` with `blood_group`, `gender`, `city`, and an 18+ `date_of_birth`.

11. **How does email login work without breaking existing duplicate emails?**
    `UserLoginForm.clean()` checks whether the login identifier matches a username; if not, it looks up `User.objects.filter(email__iexact=identifier)`. If exactly 1 user matches, it resolves to their username and authenticates. If multiple legacy accounts share an email, it asks the user to log in with their username instead of guessing.

12. **How is the app protected against CSRF, open redirects, and XSS?**
    All state-changing actions (including logout, request status changes, offers, and offer transitions) require `POST` + `{% csrf_token %}`. Login `next` URLs are validated with `url_has_allowed_host_and_scheme()`. Django templates auto-escape HTML, and `static/js/map.js` escapes hospital JSON fields with `escapeHtml()` before rendering Leaflet popups.

13. **How is rate limiting implemented and what is its limitation?**
    `core/rate_limit.py` uses Django's cache to limit login (`5/5 min`), admin login (`5/5 min`), registration (`5/15 min`), and contact (`5/15 min`), returning HTTP `429`. `X-Forwarded-For` is trusted only when `IS_VERCEL` is `True`. Because `CACHES` is not configured, it uses `LocMemCache` (per-process), so limits reset on restarts and aren't shared across serverless instances.

14. **Why did OpenStreetMap tiles show "403 Access blocked" and how was it fixed?**
    Django's default `Referrer-Policy: same-origin` strips the `Referer` header on cross-origin tile requests, violating OpenStreetMap's tile usage policy. Setting `SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'` in `config/settings.py` sends the origin safely and restores tile loading.

15. **How does database selection work between local dev and production?**
    In `config/settings.py`, `DATABASE_URL` selects PostgreSQL (`dj-database-url` + `psycopg[binary]`) for production on Vercel (and raises `ImproperlyConfigured` if `VERCEL` is set without `DATABASE_URL`). Locally, `USE_MYSQL` defaults to `False` (SQLite `db.sqlite3`); if `USE_MYSQL=True` and MySQL is unreachable, Django raises `ImproperlyConfigured` instead of silently switching to SQLite.
