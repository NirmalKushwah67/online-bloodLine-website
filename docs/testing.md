# BloodLine+ — Test Cases & Verification Results

Run command (local SQLite):
```powershell
$env:USE_MYSQL='False'; python manage.py test
```

*(Result summary updated at the bottom of this file from the latest test run.)*

## `core/tests.py` (29 tests)

| Test Method | What It Checks | Expected Result |
| :--- | :--- | :--- |
| `test_home_page_status_code` | GET `/` | HTTP 200 |
| `test_donor_search_page` | GET `/donors/search/?blood_group=O%2B&city=Indore` | HTTP 200, matching donor shown |
| `test_create_blood_request` | Authenticated POST `/requests/create/` with valid future date | HTTP 302 redirect, 1 `BloodRequest` created |
| `test_hospitals_api_json` | GET `/hospitals/api/json/` | HTTP 200 JSON with `hospitals` list |
| `test_static_css_loads_with_debug_false` | GET `/static/css/style.css` with `DEBUG=False` | HTTP 200, `text/css` |
| `test_donor_responses_visibility` | Offer name/message checked as anonymous, other user, responder, owner, admin | Visible only to owner, that responder, and admin |
| `test_urgency_ordering_emergency_to_low` | List view ordering of `LOW`, `MEDIUM`, `HIGH`, `EMERGENCY` | Ordered `EMERGENCY, HIGH, MEDIUM, LOW` |
| `test_available_donors_checkbox_uncheck` | Default `/donors/search/` vs `?submitted=1` unchecked | Default hides unavailable; unchecked shows both |
| `test_contact_form_saves_message` | POST `/contact/` | HTTP 302, 1 `ContactMessage` saved |
| `test_blood_request_rejects_past_date_and_zero_units` | POST past `required_date` and `units_required=0` | HTTP 200 error, 0 requests created |
| `test_under_18_donor_rejected` | POST donor profile with 16-year-old DOB | HTTP 200 error containing age message |
| `test_donor_medical_notes_and_dob_owner_and_admin_only` | View `/donors/<id>/` as anon, other user, owner, admin | DOB & medical notes shown only to owner and admin |
| `test_registration_blocks_admin_and_hospital_roles` | POST `/users/register/` with `ADMIN` and `HOSPITAL` | HTTP 200 error, users not created |
| `test_login_next_url_blocks_external_redirect` | POST `/users/login/?next=https://evil.example.com/phish` | Redirects to `/users/dashboard/` |
| `test_status_update_requires_post_and_owner_permission` | GET status URL, non-owner POST, owner POST | GET returns 405; non-owner blocked; owner updates |
| `test_profile_picture_rejects_invalid_file` | POST `.txt` file as `profile_picture` | HTTP 200 validation error, not saved |
| `test_login_rate_limiting_returns_429` | 6 POST attempts to `/users/login/` | 6th returns HTTP 429 |
| `test_referrer_policy_header_allows_osm_tiles` | GET `/map/` response header | `Referrer-Policy: strict-origin-when-cross-origin` |
| `test_city_dropdown_and_legacy_city_preservation` | Search dropdown & profile edit for legacy city `Bhopal` | 7 target cities listed; `Bhopal (Existing)` preserved |
| `test_hospitals_views_and_api_filter_to_target_cities` | `/hospitals/`, `/hospitals/blood-centers/`, `/hospitals/api/json/` with old Ahmedabad row | Ahmedabad excluded from views/API; row stays in DB |
| `test_registration_enforces_password_validators` | POST short (`1234`), common (`password`), strong password | Weak rejected with error; strong succeeds |
| `test_logout_requires_post` | GET and POST `/users/logout/` | GET returns 405 (still logged in); POST logs out |
| `test_out_of_city_records_hidden_without_deleting` | Home, Donor Search, Requests, Hospital Detail with Ahmedabad records | Hidden (hospital detail 404); rows remain in DB |
| `test_no_auto_donor_profile_and_required_fields_with_adult_dob` | User creation, registration without DOB, empty donor form | No auto `DonorProfile`; missing DOB/fields rejected |
| `test_home_has_no_fake_numbers_apollo_verified_or_notified` | GET `/` with no active requests | No `Apollo`, `1,250`, `3,480`, `Verified Donors`, `108-BLOOD`, or `will be notified` |
| `test_email_login_and_duplicate_email_blocked` | Email login, duplicate email on signup/profile, ambiguous legacy email | Unique email login works; duplicates blocked; ambiguous asks for username |
| `test_xff_ignored_off_vercel_and_trusted_on_vercel` | `get_client_ip()` with spoofed `X-Forwarded-For` | Ignored when `IS_VERCEL=False`; trusted when `True` |
| `test_admin_login_rate_limited` | 6 POST attempts to `/admin/login/` | 6th returns HTTP 429 |
| `test_use_mysql_unreachable_raises_instead_of_sqlite_fallback` | Import `config.settings` with `USE_MYSQL=True` and closed port | Exits non-zero with `ImproperlyConfigured` |

## `blood_requests/tests.py` (13 tests)

| Test Method | What It Checks | Expected Result |
| :--- | :--- | :--- |
| `test_allowed_transitions_offered_to_accepted_to_completed` | Owner POST `OFFERED -> ACCEPTED -> COMPLETED` | Both transitions succeed |
| `test_allowed_transition_offered_to_declined` | Owner POST `OFFERED -> DECLINED` | Status becomes `DECLINED` |
| `test_disallowed_transitions_are_blocked` | `OFFERED->COMPLETED`, invalid, `DECLINED->ACCEPTED`, `COMPLETED->DECLINED` | Status unchanged in all cases |
| `test_permissions_post_only_and_owner_only` | Anon, GET, donor, other user, non-owner staff | Anon 302 login; GET 405; others 403 |
| `test_cross_request_response_tampering_returns_404` | Owner of Request B updates offer belonging to Request A | HTTP 404, offer unchanged |
| `test_donor_phone_privacy_until_accepted` | View offer card phone across `OFFERED`, `DECLINED`, `ACCEPTED`, `COMPLETED` | Visible only to owner once `ACCEPTED`/`COMPLETED` |
| `test_donor_sees_own_offer_status_on_detail_and_dashboard` | Donor views request detail & dashboard | Sees `Accepted by Requester`; no owner buttons |
| `test_donor_cannot_edit_message_after_accepted` | Donor POST `/respond/` after acceptance | Original message unchanged |
| `test_donor_detail_phone_privacy_rules` | `/donors/<id>/`, `/donors/search/`, `/hospitals/api/json/` | Phone shown only to donor, admin, or accepted/completed requester; never in search/API |
| `test_completed_offer_creates_single_donation_record_and_keeps_request_active` | Complete offer twice | 1 `DonationRecord`, `total_donations + 1`, `last_donation_date = today`, request stays `ACTIVE` |
| `test_requester_contact_phone_privacy_rules` | View `blood_req.contact_phone` across roles & statuses | Shown only to owner, admin, or accepted/completed donor |
| `test_offer_requires_compatible_group_profile_active_and_not_past` | Missing profile, incompatible `A+ -> O+`, compatible `O- -> AB+`, past date, cancelled request | Only valid compatible active future offer succeeds; message avoids `"has been notified"` |
| `test_donor_cannot_complete_two_donations_in_one_gap` | Two `ACCEPTED` offers for same donor; complete both | 1st succeeds; 2nd blocked (stays `ACCEPTED`, 1 record) |

## `donors/tests.py` (8 tests)

| Test Method | What It Checks | Expected Result |
| :--- | :--- | :--- |
| `test_male_gap_day_89_and_90` | `gender='M'` last donated 89 vs 90 days ago | Day 89 ineligible; Day 90 eligible |
| `test_female_other_blank_gap_day_119_and_120` | `gender` `'F'`, `'O'`, `''` last donated 119 vs 120 days ago | Day 119 ineligible; Day 120 eligible |
| `test_search_lists_eligible_first_and_shows_disclaimer` | Donor search ordering & labels | Eligible listed first; shows `Not eligible until <date>` & screening disclaimer |
| `test_detail_shows_eligibility_and_disclaimer` | Donor detail page for ineligible donor | Shows next eligible date & screening disclaimer |
| `test_new_offer_blocked_during_cooldown` | Ineligible donor visits & POSTs offer | Form hidden; POST blocked; 0 `RequestResponse` |
| `test_accepting_offer_blocked_if_donor_no_longer_eligible` | Donor becomes ineligible before owner accepts | Status stays `OFFERED` |
| `test_donor_form_preserves_hospital_and_admin_roles` | `HOSPITAL` & `ADMIN` save `/donors/register/` | Roles remain `HOSPITAL` and `ADMIN` |
| `test_donor_form_rejects_future_last_donation_date` | POST tomorrow as `last_donation_date` | HTTP 200 error, profile not created |

## `hospitals/tests.py` (7 tests)

| Test Method | What It Checks | Expected Result |
| :--- | :--- | :--- |
| `test_permissions_non_hospital_blocked` | Anon, `DONOR`, non-`HOSPITAL` `is_staff` access dashboard | Anon 302 login; others 403 |
| `test_unlinked_hospital_user_sees_notice` | `HOSPITAL` user with `hospital=None` | Shows `"No Linked Hospital or Blood Bank"`, no save button |
| `test_hospital_user_updates_only_own_linked_hospital_all_8_groups` | GET creates 0 rows; POST updates all 8 groups (ignoring tampered `hospital_id`) | Only own hospital updated (8 rows); other hospital unchanged |
| `test_opening_dashboard_and_saving_unchanged_do_not_change_last_updated` | GET, invalid POST, valid POST keeping `O+=4` | `O+` `last_updated` timestamp untouched |
| `test_rejects_negative_and_non_numeric_values` | POST `-1`, `'abc'`, `'2.5'`, `''` | HTTP 200 error, stock value unchanged |
| `test_public_registration_still_blocks_hospital_and_ignores_hospital_link` | Register/profile POST attempting `HOSPITAL` & `hospital` FK | Blocked / ignored |
| `test_public_pages_show_stock_last_updated_and_confirmation_note` | `/hospitals/<id>/`, `/hospitals/`, `/hospitals/blood-centers/` | Shows units, `Last updated`, and `Call to confirm availability` |

---

## Latest Run Result
- Command: `$env:USE_MYSQL='False'; python manage.py test`
- Result: **57/57 tests passed — `OK`** (`Ran 57 tests in 81.846s`, `System check identified no issues (0 silenced)`).
