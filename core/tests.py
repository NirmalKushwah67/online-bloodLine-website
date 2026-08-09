from django.test import TestCase, Client
from django.urls import reverse
from users.models import User
from donors.models import DonorProfile
from blood_requests.models import BloodRequest
from hospitals.models import Hospital

class BloodConnectSystemTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            first_name='Test',
            last_name='User',
            email='test@example.com',
            password='Password123!',
            user_type='DONOR',
            blood_group='O+',
            city='Ahmedabad'
        )
        self.donor_profile, _ = DonorProfile.objects.get_or_create(
            user=self.user,
            defaults={
                'blood_group': 'O+',
                'city': 'Ahmedabad',
                'is_available': True
            }
        )
        self.donor_profile.is_available = True
        self.donor_profile.save()

        self.hospital = Hospital.objects.create(
            name='Test Hospital',
            hospital_type='GOVERNMENT',
            city='Ahmedabad',
            address='Test Address',
            contact_phone='+91 99999 88888',
            latitude=23.0,
            longitude=72.5
        )

    def test_home_page_status_code(self):
        response = self.client.get(reverse('core:home'))
        self.assertEqual(response.status_code, 200)

    def test_donor_search_page(self):
        response = self.client.get(reverse('donors:search') + '?blood_group=O%2B&city=Ahmedabad')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test User')

    def test_create_blood_request(self):
        self.client.login(username='testuser', password='Password123!')
        response = self.client.post(reverse('blood_requests:create'), {
            'patient_name': 'Test Patient',
            'blood_group': 'O+',
            'units_required': 2,
            'hospital_name': 'Test Hospital',
            'city': 'Ahmedabad',
            'address': 'Test Hospital Address',
            'urgency': 'EMERGENCY',
            'required_date': '2026-08-15',
            'contact_name': 'Test Contact',
            'contact_phone': '+91 98765 43210',
            'additional_notes': 'Urgent requirement'
        })
        self.assertEqual(response.status_code, 302) # Redirect to detail page
        self.assertEqual(BloodRequest.objects.count(), 1)

    def test_hospitals_api_json(self):
        response = self.client.get(reverse('hospitals:api_json'))
        self.assertEqual(response.status_code, 200)
        json_data = response.json()
        self.assertIn('hospitals', json_data)
        self.assertEqual(len(json_data['hospitals']), 1)
