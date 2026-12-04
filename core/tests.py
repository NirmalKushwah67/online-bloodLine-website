from django.test import TestCase, Client, override_settings
from django.urls import reverse
from users.models import User
from donors.models import DonorProfile
from blood_requests.models import BloodRequest, RequestResponse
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

    @override_settings(DEBUG=False)
    def test_static_css_loads_with_debug_false(self):
        response = self.client.get('/static/css/style.css')
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/css', response.get('Content-Type', ''))

    def test_donor_responses_visibility(self):
        responder = User.objects.create_user(
            username='responder_user',
            first_name='Responder',
            last_name='One',
            password='Password123!',
            user_type='DONOR',
        )
        other_user = User.objects.create_user(
            username='other_user',
            first_name='Other',
            last_name='Viewer',
            password='Password123!',
            user_type='DONOR',
        )
        admin_user = User.objects.create_user(
            username='staff_admin',
            password='Password123!',
            is_staff=True,
        )
        blood_req = BloodRequest.objects.create(
            requester=self.user,
            patient_name='Patient Alpha',
            blood_group='O+',
            units_required=1,
            hospital_name='Test Hospital',
            city='Ahmedabad',
            address='Hospital Road',
            urgency='HIGH',
            required_date='2026-12-20',
            contact_name='Contact Person',
            contact_phone='+91 9876543210',
        )
        RequestResponse.objects.create(
            blood_request=blood_req,
            donor=responder,
            message='Secret donor offer message',
        )
        detail_url = reverse('blood_requests:detail', args=[blood_req.pk])

        # Anonymous user cannot see responder name or message
        anon_resp = self.client.get(detail_url)
        self.assertNotContains(anon_resp, 'Responder One')
        self.assertNotContains(anon_resp, 'Secret donor offer message')

        # Unrelated logged-in user cannot see responder name or message
        self.client.force_login(other_user)
        other_resp = self.client.get(detail_url)
        self.assertNotContains(other_resp, 'Responder One')
        self.assertNotContains(other_resp, 'Secret donor offer message')

        # Responder can see their own response
        self.client.force_login(responder)
        self.assertContains(self.client.get(detail_url), 'Secret donor offer message')

        # Request owner can see the response
        self.client.force_login(self.user)
        owner_resp = self.client.get(detail_url)
        self.assertContains(owner_resp, 'Responder One')
        self.assertContains(owner_resp, 'Secret donor offer message')

        # Admin (is_staff) can see the response
        self.client.force_login(admin_user)
        admin_resp = self.client.get(detail_url)
        self.assertContains(admin_resp, 'Responder One')
        self.assertContains(admin_resp, 'Secret donor offer message')
