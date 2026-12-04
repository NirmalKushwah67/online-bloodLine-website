import os
import sys
import django
from datetime import date, timedelta

# Set up Django Environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.utils.crypto import get_random_string
from users.models import User
from donors.models import DonorProfile, DonationRecord
from blood_requests.models import BloodRequest, RequestResponse
from hospitals.models import Hospital, BloodStock

def run_seed():
    print("=== SEEDING BLOODCONNECT+ DEMO DATA ===")

    # 1. Create Superuser / Admin User (only if SEED_ADMIN_PASSWORD is set in env)
    admin_password = os.environ.get('SEED_ADMIN_PASSWORD')
    if admin_password:
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'first_name': 'System',
                'last_name': 'Admin',
                'email': 'admin@bloodconnect.org',
                'user_type': 'ADMIN',
                'is_staff': True,
                'is_superuser': True,
                'city': 'Ahmedabad',
                'phone_number': '+91 98765 00000',
            }
        )
        if created:
            admin_user.set_password(admin_password)
            admin_user.save()
            print("Created Superuser: admin (password from SEED_ADMIN_PASSWORD)")

    # 2. Create Sample Hospitals & Regional Blood Banks
    hospitals_data = [
        {
            'name': 'Civil Hospital & Apex Blood Bank',
            'type': 'GOVERNMENT',
            'city': 'Ahmedabad',
            'state': 'Gujarat',
            'address': 'Asarwa, Near GCS College, Ahmedabad - 380016',
            'phone': '+91 79 2268 3721',
            'emergency_phone': '+91 79 2268 1080',
            'lat': 23.0531,
            'lng': 72.5922,
            'operates_24_7': True,
        },
        {
            'name': 'Apollo Multispecialty Hospital',
            'type': 'PRIVATE',
            'city': 'Ahmedabad',
            'state': 'Gujarat',
            'address': 'Plot 1A, Bhat GIDC Estate, Gandhinagar Highway, Ahmedabad - 382428',
            'phone': '+91 79 6670 1800',
            'emergency_phone': '+91 79 6670 1066',
            'lat': 23.1118,
            'lng': 72.6247,
            'operates_24_7': True,
        },
        {
            'name': 'Indian Red Cross Society Blood Bank',
            'type': 'BLOOD_BANK',
            'city': 'Ahmedabad',
            'state': 'Gujarat',
            'address': 'Ashram Road, Opp Old Vadaj Bus Stop, Ahmedabad - 380013',
            'phone': '+91 79 2755 1234',
            'emergency_phone': '+91 79 2755 9999',
            'lat': 23.0300,
            'lng': 72.5800,
            'operates_24_7': True,
        },
        {
            'name': 'Sterling Hospital & Trauma Center',
            'type': 'PRIVATE',
            'city': 'Ahmedabad',
            'state': 'Gujarat',
            'address': 'Sterling Hospital Road, Memnagar, Ahmedabad - 380052',
            'phone': '+91 79 4001 0000',
            'emergency_phone': '+91 79 4001 0108',
            'lat': 23.0505,
            'lng': 72.5350,
            'operates_24_7': True,
        },
        {
            'name': 'AIIMS Trauma Center & Blood Transfusion Unit',
            'type': 'GOVERNMENT',
            'city': 'New Delhi',
            'state': 'Delhi',
            'address': 'Sri Aurobindo Marg, Ansari Nagar, New Delhi - 110029',
            'phone': '+91 11 2658 8500',
            'emergency_phone': '+91 11 2658 1080',
            'lat': 28.5672,
            'lng': 77.2100,
            'operates_24_7': True,
        },
    ]

    hospitals_objs = []
    for hd in hospitals_data:
        h, _ = Hospital.objects.get_or_create(
            name=hd['name'],
            defaults={
                'hospital_type': hd['type'],
                'city': hd['city'],
                'state': hd['state'],
                'address': hd['address'],
                'contact_phone': hd['phone'],
                'emergency_phone': hd['emergency_phone'],
                'latitude': hd['lat'],
                'longitude': hd['lng'],
                'operates_24_7': hd['operates_24_7'],
            }
        )
        hospitals_objs.append(h)
        # Create blood stock levels
        for bg in ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']:
            import random
            units = random.randint(3, 25)
            BloodStock.objects.update_or_create(
                hospital=h, blood_group=bg,
                defaults={'units_available': units}
            )
    print(f"Seeded {len(hospitals_objs)} Hospitals & Blood Centers with Stock Levels.")

    # 3. Create Sample Voluntary Donors
    donors_list = [
        {
            'username': 'rahul_sharma',
            'name': ('Rahul', 'Sharma'),
            'email': 'rahul@example.com',
            'blood': 'O+',
            'city': 'Ahmedabad',
            'phone': '+91 98250 11223',
            'dob': date(1996, 5, 14),
            'available': True,
            'last_donated': date.today() - timedelta(days=120),
        },
        {
            'username': 'priya_patel',
            'name': ('Priya', 'Patel'),
            'email': 'priya@example.com',
            'blood': 'A+',
            'city': 'Ahmedabad',
            'phone': '+91 98980 44556',
            'dob': date(1998, 11, 22),
            'available': True,
            'last_donated': date.today() - timedelta(days=180),
        },
        {
            'username': 'amit_verma',
            'name': ('Amit', 'Verma'),
            'email': 'amit@example.com',
            'blood': 'B+',
            'city': 'Ahmedabad',
            'phone': '+91 97129 77889',
            'dob': date(1992, 3, 9),
            'available': True,
            'last_donated': None,
        },
        {
            'username': 'sneha_gupta',
            'name': ('Sneha', 'Gupta'),
            'email': 'sneha@example.com',
            'blood': 'O-',
            'city': 'New Delhi',
            'phone': '+91 99100 33445',
            'dob': date(1995, 8, 30),
            'available': True,
            'last_donated': date.today() - timedelta(days=95),
        },
        {
            'username': 'vikram_singh',
            'name': ('Vikram', 'Singh'),
            'email': 'vikram@example.com',
            'blood': 'AB+',
            'city': 'Mumbai',
            'phone': '+91 98200 55667',
            'dob': date(1990, 1, 15),
            'available': True,
            'last_donated': date.today() - timedelta(days=200),
        },
    ]

    donor_users = []
    for dd in donors_list:
        u, u_created = User.objects.get_or_create(
            username=dd['username'],
            defaults={
                'first_name': dd['name'][0],
                'last_name': dd['name'][1],
                'email': dd['email'],
                'user_type': 'DONOR',
                'blood_group': dd['blood'],
                'city': dd['city'],
                'phone_number': dd['phone'],
                'date_of_birth': dd['dob'],
            }
        )
        if u_created:
            u.set_password(get_random_string(20))
            u.save()

        dp, _ = DonorProfile.objects.update_or_create(
            user=u,
            defaults={
                'blood_group': dd['blood'],
                'gender': 'M' if dd['username'] != 'priya_patel' and dd['username'] != 'sneha_gupta' else 'F',
                'date_of_birth': dd['dob'],
                'is_available': dd['available'],
                'last_donation_date': dd['last_donated'],
                'city': dd['city'],
                'total_donations': 3 if dd['last_donated'] else 0,
            }
        )
        donor_users.append(u)

        if dd['last_donated']:
            DonationRecord.objects.get_or_create(
                donor=dp,
                hospital_name='Civil Hospital',
                donation_date=dd['last_donated'],
                defaults={'units_donated': 1, 'status': 'COMPLETED'}
            )

    print(f"Seeded {len(donor_users)} Voluntary Donor Accounts.")

    # 4. Create Sample Emergency Blood Requests
    requests_data = [
        {
            'patient': 'Ramesh Mehta',
            'blood': 'B+',
            'units': 2,
            'hospital': 'Apollo Multispecialty Hospital',
            'city': 'Ahmedabad',
            'address': 'Plot 1A, Bhat GIDC Estate, Ahmedabad',
            'urgency': 'EMERGENCY',
            'req_date': date.today() + timedelta(days=1),
            'contact_name': 'Kavita Mehta',
            'contact_phone': '+91 98240 99887',
            'requester': donor_users[0],
            'status': 'ACTIVE',
        },
        {
            'patient': 'Aarav Joshi',
            'blood': 'O-',
            'units': 1,
            'hospital': 'Civil Hospital & Apex Blood Bank',
            'city': 'Ahmedabad',
            'address': 'Asarwa, Ahmedabad',
            'urgency': 'HIGH',
            'req_date': date.today() + timedelta(days=2),
            'contact_name': 'Suresh Joshi',
            'contact_phone': '+91 97230 44332',
            'requester': donor_users[1],
            'status': 'ACTIVE',
        },
        {
            'patient': 'Sunita Rao',
            'blood': 'A+',
            'units': 3,
            'hospital': 'AIIMS Trauma Center',
            'city': 'New Delhi',
            'address': 'Ansari Nagar, New Delhi',
            'urgency': 'EMERGENCY',
            'req_date': date.today(),
            'contact_name': 'Rajesh Rao',
            'contact_phone': '+91 98110 55443',
            'requester': donor_users[3],
            'status': 'ACTIVE',
        },
    ]

    for rd in requests_data:
        req_obj, _ = BloodRequest.objects.get_or_create(
            patient_name=rd['patient'],
            blood_group=rd['blood'],
            defaults={
                'requester': rd['requester'],
                'units_required': rd['units'],
                'hospital_name': rd['hospital'],
                'city': rd['city'],
                'address': rd['address'],
                'urgency': rd['urgency'],
                'required_date': rd['req_date'],
                'contact_name': rd['contact_name'],
                'contact_phone': rd['contact_phone'],
                'status': rd['status'],
            }
        )

    print("Seeded Active Emergency Blood Requests.")
    print("=== SEEDING COMPLETED SUCCESSFULLY ===")

if __name__ == '__main__':
    run_seed()
