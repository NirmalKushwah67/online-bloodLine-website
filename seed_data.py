import os
import django
from datetime import date, timedelta


def _resolve_password(env_var_name):
    value = os.environ.get(env_var_name)
    if value:
        return value, f"environment variable {env_var_name}"
    from django.utils.crypto import get_random_string
    return get_random_string(20), f"randomly generated (set {env_var_name} to choose a local password)"


def seed_demo_records(allow_demo_mode=False, quiet=False):
    from django.conf import settings
    from django.utils import timezone
    from users.models import User
    from donors.models import DonorProfile, DonationRecord
    from blood_requests.models import BloodRequest
    from hospitals.models import Hospital, BloodStock

    if allow_demo_mode:
        if os.environ.get('DEMO_MODE', '').lower() not in ('true', '1', 't'):
            raise RuntimeError("DEMO_MODE=True is required for automatic demo seeding.")
    elif os.environ.get('VERCEL') or not settings.DEBUG:
        raise RuntimeError("Demo seed_data.py must never run in production (DEBUG=False or VERCEL).")

    if not quiet:
        print("=== SEEDING (Demo) DATA FOR LOCAL DEVELOPMENT ONLY ===")
    today = timezone.localdate()
    admin_password, admin_pw_source = _resolve_password('SEED_ADMIN_PASSWORD')
    demo_password, demo_pw_source = _resolve_password('SEED_DEMO_PASSWORD')

    # 1. Admin Account
    admin_user, admin_created = User.objects.get_or_create(
        username='admin',
        defaults={
            'first_name': 'System',
            'last_name': 'Admin',
            'email': 'admin@bloodline.example',
            'user_type': 'ADMIN',
            'is_staff': True,
            'is_superuser': True,
            'city': 'Indore',
            'phone_number': '+91 00000 00000',
            'date_of_birth': date(1990, 1, 1),
        },
    )
    if admin_created:
        admin_user.set_password(admin_password)
        admin_user.save()

    # 2. (Demo) Blood Banks with Sample Stock
    demo_blood_banks = [
        {
            'name': 'Indore Central Blood Bank (Demo)',
            'type': 'BLOOD_BANK',
            'city': 'Indore',
            'state': 'Madhya Pradesh',
            'address': 'Demo Address 1, Indore, MP (Sample Only)',
            'phone': '+91 00000 00001',
            'emergency_phone': '+91 00000 00101',
            'lat': 22.7196,
            'lng': 75.8577,
            'operates_24_7': True,
            'stock': {'A+': 6, 'A-': 2, 'B+': 8, 'B-': 1, 'AB+': 3, 'AB-': 1, 'O+': 10, 'O-': 2},
        },
        {
            'name': 'Ujjain Regional Blood Center (Demo)',
            'type': 'BLOOD_BANK',
            'city': 'Ujjain',
            'state': 'Madhya Pradesh',
            'address': 'Demo Address 2, Ujjain, MP (Sample Only)',
            'phone': '+91 00000 00002',
            'emergency_phone': '+91 00000 00102',
            'lat': 23.1765,
            'lng': 75.7885,
            'operates_24_7': True,
            'stock': {'A+': 4, 'A-': 1, 'B+': 5, 'B-': 2, 'AB+': 2, 'AB-': 0, 'O+': 7, 'O-': 1},
        },
        {
            'name': 'Dewas Blood Storage Bank (Demo)',
            'type': 'BLOOD_BANK',
            'city': 'Dewas',
            'state': 'Madhya Pradesh',
            'address': 'Demo Address 3, Dewas, MP (Sample Only)',
            'phone': '+91 00000 00003',
            'emergency_phone': '+91 00000 00103',
            'lat': 22.9676,
            'lng': 76.0534,
            'operates_24_7': False,
            'stock': {'A+': 3, 'A-': 0, 'B+': 4, 'B-': 1, 'AB+': 1, 'AB-': 0, 'O+': 5, 'O-': 1},
        },
        {
            'name': 'Khargone Blood Center (Demo)',
            'type': 'BLOOD_BANK',
            'city': 'Khargone',
            'state': 'Madhya Pradesh',
            'address': 'Demo Address 4, Khargone, MP (Sample Only)',
            'phone': '+91 00000 00004',
            'emergency_phone': '+91 00000 00104',
            'lat': 21.8235,
            'lng': 75.6102,
            'operates_24_7': True,
            'stock': {'A+': 2, 'A-': 1, 'B+': 3, 'B-': 0, 'AB+': 2, 'AB-': 1, 'O+': 6, 'O-': 2},
        },
        {
            'name': 'Dhar District Blood Bank (Demo)',
            'type': 'BLOOD_BANK',
            'city': 'Dhar',
            'state': 'Madhya Pradesh',
            'address': 'Demo Address 5, Dhar, MP (Sample Only)',
            'phone': '+91 00000 00005',
            'emergency_phone': '+91 00000 00105',
            'lat': 22.6013,
            'lng': 75.3025,
            'operates_24_7': False,
            'stock': {'A+': 3, 'A-': 1, 'B+': 2, 'B-': 1, 'AB+': 1, 'AB-': 0, 'O+': 4, 'O-': 1},
        },
    ]

    primary_bank = None
    for bank in demo_blood_banks:
        hosp, _ = Hospital.objects.get_or_create(
            name=bank['name'],
            defaults={
                'hospital_type': bank['type'],
                'city': bank['city'],
                'state': bank['state'],
                'address': bank['address'],
                'contact_phone': bank['phone'],
                'emergency_phone': bank['emergency_phone'],
                'latitude': bank['lat'],
                'longitude': bank['lng'],
                'operates_24_7': bank['operates_24_7'],
            },
        )
        if primary_bank is None:
            primary_bank = hosp
        for bg, units in bank['stock'].items():
            BloodStock.objects.get_or_create(
                hospital=hosp,
                blood_group=bg,
                defaults={'units_available': units},
            )

    # 3. Linked HOSPITAL Staff User
    hospital_user, hosp_user_created = User.objects.get_or_create(
        username='demo_hospital_indore',
        defaults={
            'first_name': 'Indore Bank',
            'last_name': 'Staff (Demo)',
            'email': 'hospital_indore@bloodline.example',
            'user_type': 'HOSPITAL',
            'hospital': primary_bank,
            'city': 'Indore',
            'phone_number': '+91 00000 00999',
            'date_of_birth': date(1988, 3, 12),
        },
    )
    if hosp_user_created:
        hospital_user.set_password(demo_password)
        hospital_user.save()
    elif hospital_user.hospital_id is None and primary_bank is not None:
        hospital_user.hospital = primary_bank
        hospital_user.save(update_fields=['hospital'])

    # 4. Three (Demo) Donors with Different Blood Groups & Complete Details
    demo_donors = [
        {
            'username': 'demo_donor_indore',
            'first_name': 'Asha',
            'last_name': 'Donor (Demo)',
            'email': 'donor_indore@bloodline.example',
            'blood_group': 'O-',
            'gender': 'F',
            'city': 'Indore',
            'address': 'Demo Area 1, Indore, MP',
            'phone': '+91 00000 10001',
            'dob': date(1996, 5, 14),
            'available': True,
            'last_donated': today - timedelta(days=150),  # Eligible (F >= 120d)
        },
        {
            'username': 'demo_donor_khargone',
            'first_name': 'Rohan',
            'last_name': 'Donor (Demo)',
            'email': 'donor_khargone@bloodline.example',
            'blood_group': 'B+',
            'gender': 'M',
            'city': 'Khargone',
            'address': 'Demo Area 2, Khargone, MP',
            'phone': '+91 00000 10002',
            'dob': date(1998, 9, 22),
            'available': True,
            'last_donated': today - timedelta(days=120),  # Eligible (M >= 90d)
        },
        {
            'username': 'demo_donor_mhow',
            'first_name': 'Karan',
            'last_name': 'Donor (Demo)',
            'email': 'donor_mhow@bloodline.example',
            'blood_group': 'A+',
            'gender': 'M',
            'city': 'Mhow (Dr. Ambedkar Nagar)',
            'address': 'Demo Area 3, Mhow, MP',
            'phone': '+91 00000 10003',
            'dob': date(1994, 11, 3),
            'available': True,
            'last_donated': today - timedelta(days=30),   # In cooldown (M < 90d)
        },
    ]

    for dd in demo_donors:
        u, u_created = User.objects.get_or_create(
            username=dd['username'],
            defaults={
                'first_name': dd['first_name'],
                'last_name': dd['last_name'],
                'email': dd['email'],
                'user_type': 'DONOR',
                'blood_group': dd['blood_group'],
                'city': dd['city'],
                'address': dd['address'],
                'phone_number': dd['phone'],
                'date_of_birth': dd['dob'],
            },
        )
        if u_created:
            u.set_password(demo_password)
            u.save()

        dp, _ = DonorProfile.objects.get_or_create(
            user=u,
            defaults={
                'blood_group': dd['blood_group'],
                'gender': dd['gender'],
                'date_of_birth': dd['dob'],
                'is_available': dd['available'],
                'last_donation_date': dd['last_donated'],
                'city': dd['city'],
                'address': dd['address'],
                'total_donations': 1 if dd['last_donated'] else 0,
            },
        )
        if dd['last_donated']:
            DonationRecord.objects.get_or_create(
                donor=dp,
                hospital_name='Indore Central Blood Bank (Demo)',
                donation_date=dd['last_donated'],
                defaults={'units_donated': 1, 'status': 'COMPLETED', 'notes': 'Sample seed record.'},
            )

    # 5. Two (Demo) Requesters
    demo_requesters = [
        {
            'username': 'demo_requester_1',
            'first_name': 'Meera',
            'last_name': 'Requester (Demo)',
            'email': 'requester1@bloodline.example',
            'blood_group': 'O+',
            'city': 'Indore',
            'address': 'Demo Colony 1, Indore, MP',
            'phone': '+91 00000 20001',
            'dob': date(1992, 4, 10),
        },
        {
            'username': 'demo_requester_2',
            'first_name': 'Vikram',
            'last_name': 'Requester (Demo)',
            'email': 'requester2@bloodline.example',
            'blood_group': 'B+',
            'city': 'Ujjain',
            'address': 'Demo Colony 2, Ujjain, MP',
            'phone': '+91 00000 20002',
            'dob': date(1991, 8, 25),
        },
    ]

    requester_users = []
    for rq in demo_requesters:
        u, u_created = User.objects.get_or_create(
            username=rq['username'],
            defaults={
                'first_name': rq['first_name'],
                'last_name': rq['last_name'],
                'email': rq['email'],
                'user_type': 'REQUESTER',
                'blood_group': rq['blood_group'],
                'city': rq['city'],
                'address': rq['address'],
                'phone_number': rq['phone'],
                'date_of_birth': rq['dob'],
            },
        )
        if u_created:
            u.set_password(demo_password)
            u.save()
        requester_users.append(u)

    # 6. Two Active (Demo) Blood Requests
    BloodRequest.objects.get_or_create(
        patient_name='Sample Patient One (Demo)',
        defaults={
            'requester': requester_users[0],
            'blood_group': 'O+',
            'units_required': 2,
            'hospital_name': 'Indore Central Blood Bank (Demo)',
            'city': 'Indore',
            'address': 'Demo Address 1, Indore, MP (Sample Only)',
            'urgency': 'EMERGENCY',
            'required_date': today + timedelta(days=1),
            'contact_name': 'Meera Requester (Demo)',
            'contact_phone': '+91 00000 20001',
            'additional_notes': 'Sample demo request for local testing only.',
            'status': 'ACTIVE',
        },
    )
    BloodRequest.objects.get_or_create(
        patient_name='Sample Patient Two (Demo)',
        defaults={
            'requester': requester_users[1],
            'blood_group': 'B+',
            'units_required': 1,
            'hospital_name': 'Ujjain Regional Blood Center (Demo)',
            'city': 'Ujjain',
            'address': 'Demo Address 2, Ujjain, MP (Sample Only)',
            'urgency': 'HIGH',
            'required_date': today + timedelta(days=2),
            'contact_name': 'Vikram Requester (Demo)',
            'contact_phone': '+91 00000 20002',
            'additional_notes': 'Sample demo request for local testing only.',
            'status': 'ACTIVE',
        },
    )

    if not quiet:
        print("Seeded summary:")
        print(f"  Blood banks (Demo) : {len(demo_blood_banks)} (with sample stock)")
        print(f"  Admin username     : admin | password source: {admin_pw_source}")
        print(f"  Hospital username  : demo_hospital_indore | linked to: {primary_bank.name} | password source: {demo_pw_source}")
        print(f"  Donor usernames    : demo_donor_indore (O-), demo_donor_khargone (B+), demo_donor_mhow (A+, in cooldown) | password source: {demo_pw_source}")
        print(f"  Requester usernames: demo_requester_1, demo_requester_2 | password source: {demo_pw_source}")
        print("  Active requests    : 2 (O+ EMERGENCY in Indore, B+ HIGH in Ujjain)")
        print("=== (Demo) SEEDING COMPLETE ===")


def run_seed():
    seed_demo_records(allow_demo_mode=False, quiet=False)


if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    django.setup()
    run_seed()
