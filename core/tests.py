from datetime import date, timedelta
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.utils import timezone
from core.models import ContactMessage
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
            'required_date': (timezone.localdate() + timedelta(days=10)).isoformat(),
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

    def test_urgency_ordering_emergency_to_low(self):
        future_date = timezone.localdate() + timedelta(days=5)
        for idx, urg in enumerate(['LOW', 'MEDIUM', 'HIGH', 'EMERGENCY']):
            BloodRequest.objects.create(
                requester=self.user,
                patient_name=f'Patient {urg}',
                blood_group='O+',
                units_required=1,
                hospital_name='Test Hospital',
                city='Ahmedabad',
                address='Hospital Road',
                urgency=urg,
                required_date=future_date,
                contact_name='Contact',
                contact_phone='+91 9876543210',
            )
        response = self.client.get(reverse('blood_requests:list'))
        ordered = [r.urgency for r in response.context['page_obj']]
        self.assertEqual(ordered, ['EMERGENCY', 'HIGH', 'MEDIUM', 'LOW'])

    def test_available_donors_checkbox_uncheck(self):
        unavail_user = User.objects.create_user(
            username='unavail_donor',
            first_name='Unavailable',
            last_name='Donor',
            password='Password123!',
            user_type='DONOR',
            blood_group='O+',
            city='Ahmedabad',
        )
        dp, _ = DonorProfile.objects.get_or_create(
            user=unavail_user,
            defaults={'blood_group': 'O+', 'city': 'Ahmedabad', 'is_available': False},
        )
        dp.is_available = False
        dp.save()

        # Default visit: only available donors shown
        default_resp = self.client.get(reverse('donors:search'))
        self.assertContains(default_resp, 'Test User')
        self.assertNotContains(default_resp, 'Unavailable Donor')

        # Submitted with checkbox unchecked: both available & unavailable donors shown
        unchecked_resp = self.client.get(reverse('donors:search') + '?submitted=1')
        self.assertContains(unchecked_resp, 'Test User')
        self.assertContains(unchecked_resp, 'Unavailable Donor')
        self.assertEqual(unchecked_resp.context['available_only'], '0')

    def test_contact_form_saves_message(self):
        resp = self.client.post(reverse('core:contact'), {
            'name': 'Nirmal',
            'email': 'nirmal@example.com',
            'subject': 'Urgent Help',
            'message': 'Need assistance with blood bank listing.',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertEqual(ContactMessage.objects.first().subject, 'Urgent Help')

    def test_blood_request_rejects_past_date_and_zero_units(self):
        self.client.login(username='testuser', password='Password123!')
        past_date = (timezone.localdate() - timedelta(days=1)).isoformat()
        resp = self.client.post(reverse('blood_requests:create'), {
            'patient_name': 'Test Patient',
            'blood_group': 'O+',
            'units_required': 0,
            'hospital_name': 'Test Hospital',
            'city': 'Ahmedabad',
            'address': 'Test Address',
            'urgency': 'HIGH',
            'required_date': past_date,
            'contact_name': 'Contact',
            'contact_phone': '+91 9876543210',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(BloodRequest.objects.count(), 0)

    def test_under_18_donor_rejected(self):
        under_18_dob = (timezone.localdate() - timedelta(days=365 * 16)).isoformat()
        self.client.login(username='testuser', password='Password123!')
        resp = self.client.post(reverse('donors:register_donor'), {
            'blood_group': 'O+',
            'gender': 'M',
            'date_of_birth': under_18_dob,
            'city': 'Ahmedabad',
            'address': 'Area',
            'is_available': 'on',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'at least 18 years old')
