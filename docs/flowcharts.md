# BloodLine+ — Application Flowcharts

## 1. Registration & Login Flow

```mermaid
flowchart TD
    A["Visitor opens /users/register/"] --> B{"POST request?"}
    B -- No --> C["Render empty UserRegistrationForm"]
    B -- Yes --> D{"Rate limit OK?<br/>(5 / 15 min per IP)"}
    D -- No --> E["Return HTTP 429"]
    D -- Yes --> F{"Form valid?<br/>role in DONOR/REQUESTER,<br/>unique email, 18+ DOB,<br/>validate_password(), phone >= 10 digits"}
    F -- No --> G["Re-render form with field errors"]
    F -- Yes --> H["Create User in transaction.atomic()<br/>(No auto DonorProfile)"]
    H --> I["Log in user & redirect to /users/dashboard/"]

    L1["Visitor opens /users/login/"] --> L2{"POST request?"}
    L2 -- No --> L3["Render UserLoginForm"]
    L2 -- Yes --> L4{"Rate limit OK?<br/>(5 / 5 min per IP)"}
    L4 -- No --> L5["Return HTTP 429"]
    L4 -- Yes --> L6{"Identifier matches username<br/>or unique email (iexact)?"}
    L6 -- "Multiple accounts share email" --> L7["Show error: use username"]
    L6 -- "Unique or username" --> L8{"authenticate() succeeds?"}
    L8 -- No --> L9["Show invalid credentials error"]
    L8 -- Yes --> L10{"Valid internal next URL?"}
    L10 -- Yes --> L11["Redirect to next URL"]
    L10 -- No --> L12["Redirect to /users/dashboard/"]
```

---

## 2. Posting an Emergency Blood Request

```mermaid
flowchart TD
    A["User visits /requests/create/"] --> B{"Authenticated?"}
    B -- No --> C["Redirect to /users/login/?next=/requests/create/"]
    B -- Yes --> D{"POST request?"}
    D -- No --> E["Render BloodRequestForm<br/>(pre-filled contact name, phone, city)"]
    D -- Yes --> F{"BloodRequestForm valid?<br/>units_required >= 1,<br/>required_date >= today,<br/>city in TARGET_CITIES"}
    F -- No --> G["Re-render form with errors"]
    F -- Yes --> H["Save BloodRequest with<br/>requester=request.user, status='ACTIVE'"]
    H --> I["Redirect to /requests/<id>/"]
```

---

## 3. Offer, Accept, Decline & Complete Flow

```mermaid
flowchart TD
    A["Donor opens /requests/<id>/"] --> B{"ACTIVE and<br/>required_date >= today?"}
    B -- No --> B1["Block new offer with message"]
    B -- Yes --> C{"Has completed DonorProfile?"}
    C -- No --> C1["Prompt to complete /donors/register/"]
    C -- Yes --> D{"Red-cell compatible?<br/>(ABO/Rh matrix)"}
    D -- No --> D1["Block: incompatible blood group"]
    D -- Yes --> E{"Eligible by donation gap?<br/>(M >= 90d; F/O/blank >= 120d)"}
    E -- No --> E1["Block: Not eligible until date"]
    E -- Yes --> F["Donor submits POST /respond/<br/>Creates RequestResponse (OFFERED)<br/>Phones stay hidden"]

    F --> G["Request owner views offer<br/>(POST + CSRF, owner only)"]
    G --> H{"Owner action?"}
    H -- Decline --> I["Update status OFFERED -> DECLINED<br/>Phones remain hidden"]
    H -- Accept --> J{"Request not CANCELLED,<br/>donor compatible & still eligible?"}
    J -- No --> J1["Block ACCEPT with error"]
    J -- Yes --> K["Update status OFFERED -> ACCEPTED<br/>Donor & requester phones now visible<br/>to each other"]

    K --> L["Owner clicks Mark Completed<br/>(POST + CSRF)"]
    L --> M{"Inside transaction.atomic():<br/>lock DonorProfile, request not CANCELLED,<br/>donor still eligible & conditional<br/>status=ACCEPTED -> COMPLETED?"}
    M -- No --> M1["Abort: no DonationRecord created"]
    M -- Yes --> N["Create 1 DonationRecord (COMPLETED)<br/>total_donations += 1<br/>last_donation_date = max(old, today)<br/>Parent BloodRequest stays ACTIVE<br/>(Mark as Fulfilled is manual)"]
```
