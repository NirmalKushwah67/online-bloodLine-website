from datetime import date, timedelta
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.utils import timezone
from core.models import ContactMessage
from users.models import User
from donors.models import DonorProfile
from blood_requests.models import BloodRequest, RequestResponse
from hospitals.models import Hospital

class BloodLineSystemTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            first_name='Test',
            last_name='User',
            email='test@example.com',
            password='Password123!',
            user_type='DONOR',
            blood_group='O+',
            city='Indore'
        )
        self.donor_profile, _ = DonorProfile.objects.get_or_create(
            user=self.user,
            defaults={
                'blood_group': 'O+',
                'city': 'Indore',
                'is_available': True
            }
        )
        self.donor_profile.is_available = True
        self.donor_profile.save()

        self.hospital = Hospital.objects.create(
            name='Test Hospital',
            hospital_type='GOVERNMENT',
            city='Indore',
            address='Test Address',
            contact_phone='+91 99999 88888',
            latitude=22.7196,
            longitude=75.8577
        )

    def test_home_page_status_code(self):
        response = self.client.get(reverse('core:home'))
        self.assertEqual(response.status_code, 200)

    def test_donor_search_page(self):
        response = self.client.get(reverse('donors:search') + '?blood_group=O%2B&city=Indore')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test User')

    def test_create_blood_request(self):
        self.client.login(username='testuser', password='Password123!')
        response = self.client.post(reverse('blood_requests:create'), {
            'patient_name': 'Test Patient',
            'blood_group': 'O+',
            'units_required': 2,
            'hospital_name': 'Test Hospital',
            'city': 'Indore',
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
            city='Indore',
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
                city='Indore',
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
            city='Indore',
        )
        dp, _ = DonorProfile.objects.get_or_create(
            user=unavail_user,
            defaults={'blood_group': 'O+', 'city': 'Indore', 'is_available': False},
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
            'city': 'Indore',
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
            'city': 'Indore',
            'address': 'Area',
            'is_available': 'on',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'at least 18 years old')

    def test_donor_medical_notes_and_dob_owner_and_admin_only(self):
        self.donor_profile.date_of_birth = date(1995, 5, 10)
        self.donor_profile.medical_notes = 'Confidential Allergy Note'
        self.donor_profile.save()

        other_user = User.objects.create_user(
            username='viewer_user',
            password='Password123!',
            user_type='REQUESTER',
        )
        admin_user = User.objects.create_user(
            username='admin_viewer',
            password='Password123!',
            is_staff=True,
        )
        url = reverse('donors:donor_detail', args=[self.donor_profile.pk])

        # Anonymous cannot see DOB, medical notes, or phone
        anon_resp = self.client.get(url)
        self.assertNotContains(anon_resp, 'Confidential Allergy Note')
        self.assertNotContains(anon_resp, '10 May 1995')

        # Other logged-in user cannot see DOB or medical notes
        self.client.force_login(other_user)
        other_resp = self.client.get(url)
        self.assertNotContains(other_resp, 'Confidential Allergy Note')
        self.assertNotContains(other_resp, '10 May 1995')

        # Owner can see DOB and medical notes
        self.client.force_login(self.user)
        owner_resp = self.client.get(url)
        self.assertContains(owner_resp, 'Confidential Allergy Note')
        self.assertContains(owner_resp, '10 May 1995')

        # Admin can see DOB and medical notes
        self.client.force_login(admin_user)
        admin_resp = self.client.get(url)
        self.assertContains(admin_resp, 'Confidential Allergy Note')
        self.assertContains(admin_resp, '10 May 1995')

    def test_registration_blocks_admin_and_hospital_roles(self):
        for role in ['ADMIN', 'HOSPITAL']:
            resp = self.client.post(reverse('users:register'), {
                'username': f'bad_{role.lower()}',
                'first_name': 'Bad',
                'last_name': 'Actor',
                'email': f'{role.lower()}@example.com',
                'phone_number': '9876543210',
                'user_type': role,
                'blood_group': 'O+',
                'city': 'Indore',
                'password': 'StrongPassword123!',
                'confirm_password': 'StrongPassword123!',
            })
            self.assertEqual(resp.status_code, 200)
            self.assertFalse(User.objects.filter(username=f'bad_{role.lower()}').exists())

    def test_login_next_url_blocks_external_redirect(self):
        resp = self.client.post(
            reverse('users:login') + '?next=https://evil.example.com/phish',
            {'username': 'testuser', 'password': 'Password123!'},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.url, reverse('users:dashboard'))

    def test_status_update_requires_post_and_owner_permission(self):
        blood_req = BloodRequest.objects.create(
            requester=self.user,
            patient_name='Patient Beta',
            blood_group='O+',
            units_required=1,
            hospital_name='Test Hospital',
            city='Indore',
            address='Hospital Road',
            urgency='HIGH',
            required_date=timezone.localdate() + timedelta(days=5),
            contact_name='Contact',
            contact_phone='+91 9876543210',
        )
        other_user = User.objects.create_user(
            username='not_owner',
            password='Password123!',
            user_type='DONOR',
        )
        status_url = reverse('blood_requests:update_status', args=[blood_req.pk, 'FULFILLED'])

        # GET must be rejected with 405
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(status_url).status_code, 405)

        # Non-owner POST cannot change status
        self.client.force_login(other_user)
        self.client.post(status_url)
        blood_req.refresh_from_db()
        self.assertEqual(blood_req.status, 'ACTIVE')

        # Owner POST updates status
        self.client.force_login(self.user)
        self.client.post(status_url)
        blood_req.refresh_from_db()
        self.assertEqual(blood_req.status, 'FULFILLED')

    def test_profile_picture_rejects_invalid_file(self):
        self.client.force_login(self.user)
        bad_file = SimpleUploadedFile('malware.txt', b'not an image', content_type='text/plain')
        resp = self.client.post(reverse('users:profile'), {
            'first_name': 'Test',
            'last_name': 'User',
            'email': 'test@example.com',
            'profile_picture': bad_file,
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Upload a valid image.')
        self.user.refresh_from_db()
        self.assertFalse(bool(self.user.profile_picture))

    def test_login_rate_limiting_returns_429(self):
        url = reverse('users:login')
        for _ in range(5):
            resp = self.client.post(url, {'username': 'testuser', 'password': 'WrongPassword'})
            self.assertEqual(resp.status_code, 200)
        blocked_resp = self.client.post(url, {'username': 'testuser', 'password': 'WrongPassword'})
        self.assertEqual(blocked_resp.status_code, 429)

    def test_referrer_policy_header_allows_osm_tiles(self):
        response = self.client.get(reverse('core:map'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get('Referrer-Policy'), 'strict-origin-when-cross-origin')

    def test_city_dropdown_and_legacy_city_preservation(self):
        search_resp = self.client.get(reverse('donors:search'))
        self.assertContains(search_resp, 'Mhow (Dr. Ambedkar Nagar)')
        self.assertContains(search_resp, 'Khargone')

        legacy_user = User.objects.create_user(
            username='legacy_city_user',
            password='Password123!',
            city='Bhopal',
        )
        self.client.force_login(legacy_user)
        profile_resp = self.client.get(reverse('users:profile'))
        self.assertContains(profile_resp, 'Bhopal (Existing)')

    def test_hospitals_views_and_api_filter_to_target_cities(self):
        old_hospital = Hospital.objects.create(
            name='Old City Hospital',
            hospital_type='BLOOD_BANK',
            city='Ahmedabad',
            address='Old Address',
            contact_phone='+91 99999 00000',
            latitude=23.0225,
            longitude=72.5714,
        )
        indore_bank = Hospital.objects.create(
            name='Indore Sample Blood Bank',
            hospital_type='BLOOD_BANK',
            city='Indore',
            address='Indore Address',
            contact_phone='+91 99999 11111',
            latitude=22.7196,
            longitude=75.8577,
        )

        # /hospitals/api/json/ excludes Ahmedabad and includes Indore
        api_resp = self.client.get(reverse('hospitals:api_json'))
        self.assertEqual(api_resp.status_code, 200)
        names = [h['name'] for h in api_resp.json()['hospitals']]
        self.assertIn('Indore Sample Blood Bank', names)
        self.assertNotIn('Old City Hospital', names)

        # /hospitals/ and /hospitals/blood-centers/ exclude Ahmedabad
        list_resp = self.client.get(reverse('hospitals:list'))
        self.assertNotContains(list_resp, 'Old City Hospital')
        self.assertContains(list_resp, 'Indore Sample Blood Bank')

        centers_resp = self.client.get(reverse('hospitals:centers'))
        self.assertNotContains(centers_resp, 'Old City Hospital')
        self.assertContains(centers_resp, 'Indore Sample Blood Bank')

        # Old record was NOT deleted from DB
        self.assertTrue(Hospital.objects.filter(pk=old_hospital.pk).exists())

    def test_registration_enforces_password_validators(self):
        url = reverse('users:register')
        base_data = {
            'username': 'newdonor1',
            'first_name': 'Ravi',
            'last_name': 'Kumar',
            'email': 'ravi@example.com',
            'phone_number': '9876543210',
            'user_type': 'DONOR',
            'blood_group': 'O+',
            'city': 'Indore',
            'date_of_birth': '1998-05-10',
        }
        # Weak/short password rejected
        weak_resp = self.client.post(url, {**base_data, 'password': '1234', 'confirm_password': '1234'})
        self.assertEqual(weak_resp.status_code, 200)
        self.assertContains(weak_resp, 'too short')
        self.assertFalse(User.objects.filter(username='newdonor1').exists())

        # Common password rejected
        common_resp = self.client.post(url, {**base_data, 'password': 'password', 'confirm_password': 'password'})
        self.assertEqual(common_resp.status_code, 200)
        self.assertContains(common_resp, 'too common')
        self.assertFalse(User.objects.filter(username='newdonor1').exists())

        # Strong password accepted
        strong_resp = self.client.post(
            url, {**base_data, 'password': 'Zx9!kLm2@pQ7', 'confirm_password': 'Zx9!kLm2@pQ7'}
        )
        self.assertEqual(strong_resp.status_code, 302)
        self.assertTrue(User.objects.filter(username='newdonor1').exists())

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        logout_url = reverse('users:logout')

        # GET must be rejected with 405 and keep user logged in
        get_resp = self.client.get(logout_url)
        self.assertEqual(get_resp.status_code, 405)
        self.assertTrue('_auth_user_id' in self.client.session)

        # POST logs the user out
        post_resp = self.client.post(logout_url)
        self.assertEqual(post_resp.status_code, 302)
        self.assertFalse('_auth_user_id' in self.client.session)

    def test_out_of_city_records_hidden_without_deleting(self):
        old_hospital = Hospital.objects.create(
            name='Legacy Ahmedabad Hospital',
            hospital_type='PRIVATE',
            city='Ahmedabad',
            address='Legacy Road',
            contact_phone='+91 99999 00001',
        )
        old_user = User.objects.create_user(
            username='legacy_donor',
            first_name='Legacy',
            last_name='Donor',
            password='Password123!',
            user_type='DONOR',
            blood_group='O+',
            city='Ahmedabad',
        )
        old_donor, _ = DonorProfile.objects.get_or_create(
            user=old_user,
            defaults={'blood_group': 'O+', 'city': 'Ahmedabad', 'is_available': True},
        )
        old_donor.city = 'Ahmedabad'
        old_donor.is_available = True
        old_donor.save(update_fields=['city', 'is_available'])

        old_req = BloodRequest.objects.create(
            requester=old_user,
            patient_name='Legacy Patient',
            blood_group='O+',
            units_required=1,
            hospital_name='Legacy Ahmedabad Hospital',
            city='Ahmedabad',
            address='Legacy Road',
            urgency='EMERGENCY',
            required_date=timezone.localdate() + timedelta(days=5),
            contact_name='Legacy Contact',
            contact_phone='+91 99999 00002',
        )

        # Logged in so patient_name would be visible if not city-filtered
        self.client.force_login(self.user)
        home_resp = self.client.get(reverse('core:home'))
        self.assertNotContains(home_resp, 'Legacy Patient')
        self.assertNotContains(home_resp, 'Legacy Ahmedabad Hospital')

        search_resp = self.client.get(reverse('donors:search') + '?submitted=1')
        self.assertNotContains(search_resp, 'Legacy Donor')

        req_resp = self.client.get(reverse('blood_requests:list'))
        self.assertNotContains(req_resp, 'Legacy Patient')

        hosp_detail_resp = self.client.get(reverse('hospitals:detail', args=[old_hospital.pk]))
        self.assertEqual(hosp_detail_resp.status_code, 404)

        # Records remain in the database untouched
        self.assertTrue(Hospital.objects.filter(pk=old_hospital.pk).exists())
        self.assertTrue(DonorProfile.objects.filter(pk=old_donor.pk).exists())
        self.assertTrue(BloodRequest.objects.filter(pk=old_req.pk).exists())

    def test_no_auto_donor_profile_and_required_fields_with_adult_dob(self):
        # ORM creation does NOT auto-create DonorProfile
        u = User.objects.create_user(
            username='no_auto_dp',
            email='noauto@example.com',
            password='Password123!',
            user_type='DONOR',
        )
        self.assertFalse(DonorProfile.objects.filter(user=u).exists())

        # Registration requires date_of_birth (18+)
        reg_url = reverse('users:register')
        missing_dob = self.client.post(reg_url, {
            'username': 'missing_dob_u',
            'first_name': 'Test',
            'last_name': 'One',
            'email': 'missdob@example.com',
            'phone_number': '9876543210',
            'user_type': 'DONOR',
            'blood_group': 'O+',
            'city': 'Indore',
            'password': 'Zx9!kLm2@pQ7',
            'confirm_password': 'Zx9!kLm2@pQ7',
        })
        self.assertEqual(missing_dob.status_code, 200)
        self.assertFalse(User.objects.filter(username='missing_dob_u').exists())

        # Valid registration still does NOT auto-create DonorProfile
        ok_reg = self.client.post(reg_url, {
            'username': 'valid_no_dp',
            'first_name': 'Test',
            'last_name': 'Two',
            'email': 'validnodp@example.com',
            'phone_number': '9876543210',
            'user_type': 'DONOR',
            'blood_group': 'B+',
            'city': 'Indore',
            'date_of_birth': '1997-01-15',
            'password': 'Zx9!kLm2@pQ7',
            'confirm_password': 'Zx9!kLm2@pQ7',
        })
        self.assertEqual(ok_reg.status_code, 302)
        new_user = User.objects.get(username='valid_no_dp')
        self.assertFalse(DonorProfile.objects.filter(user=new_user).exists())

        # Donor profile form requires blood_group, gender, city, and 18+ DOB
        self.client.force_login(new_user)
        bad_dp = self.client.post(reverse('donors:register_donor'), {
            'blood_group': '',
            'gender': '',
            'city': '',
            'date_of_birth': '',
        })
        self.assertEqual(bad_dp.status_code, 200)
        self.assertFalse(DonorProfile.objects.filter(user=new_user).exists())

    def test_home_has_no_fake_numbers_apollo_verified_or_notified(self):
        resp = self.client.get(reverse('core:home'))
        self.assertEqual(resp.status_code, 200)
        for text in ('Apollo', '1,250', '3,480', 'Verified Donors', '108-BLOOD', 'will be notified'):
            self.assertNotContains(resp, text)

    def test_email_login_and_duplicate_email_blocked(self):
        # Case-insensitive email login succeeds
        login_resp = self.client.post(reverse('users:login'), {
            'username': 'TEST@EXAMPLE.COM',
            'password': 'Password123!',
        })
        self.assertEqual(login_resp.status_code, 302)
        self.assertEqual(login_resp.url, reverse('users:dashboard'))
        self.client.logout()

        # Duplicate email rejected on registration
        dup_reg = self.client.post(reverse('users:register'), {
            'username': 'dup_email_user',
            'first_name': 'Dup',
            'last_name': 'User',
            'email': 'TEST@example.com',
            'phone_number': '9876543210',
            'user_type': 'DONOR',
            'blood_group': 'O+',
            'city': 'Indore',
            'date_of_birth': '1997-01-15',
            'password': 'Zx9!kLm2@pQ7',
            'confirm_password': 'Zx9!kLm2@pQ7',
        })
        self.assertEqual(dup_reg.status_code, 200)
        self.assertContains(dup_reg, 'already exists')
        self.assertFalse(User.objects.filter(username='dup_email_user').exists())

        # Duplicate email rejected on profile update
        second_user = User.objects.create_user(
            username='second_unique',
            email='second@example.com',
            password='Password123!',
            city='Indore',
        )
        self.client.force_login(second_user)
        dup_prof = self.client.post(reverse('users:profile'), {
            'first_name': 'Second',
            'last_name': 'User',
            'email': 'test@example.com',
            'city': 'Indore',
        })
        self.assertEqual(dup_prof.status_code, 200)
        second_user.refresh_from_db()
        self.assertEqual(second_user.email, 'second@example.com')

        # Ambiguous legacy duplicate emails require username login instead of guessing
        User.objects.create_user(
            username='dup_legacy_a', email='shared@example.com', password='Password123!'
        )
        User.objects.create_user(
            username='dup_legacy_b', email='shared@example.com', password='Password123!'
        )
        self.client.logout()
        ambig_resp = self.client.post(reverse('users:login'), {
            'username': 'shared@example.com',
            'password': 'Password123!',
        })
        self.assertEqual(ambig_resp.status_code, 200)
        self.assertContains(ambig_resp, 'Multiple accounts share this email')

    @override_settings(IS_VERCEL=False)
    def test_xff_ignored_off_vercel_and_trusted_on_vercel(self):
        from core.rate_limit import get_client_ip
        from django.test import RequestFactory

        rf = RequestFactory()
        req = rf.post('/users/login/', HTTP_X_FORWARDED_FOR='203.0.113.9, 10.0.0.1', REMOTE_ADDR='127.0.0.1')
        self.assertEqual(get_client_ip(req), '127.0.0.1')

        with override_settings(IS_VERCEL=True):
            self.assertEqual(get_client_ip(req), '203.0.113.9')

    def test_admin_login_rate_limited(self):
        url = '/admin/login/'
        for _ in range(5):
            resp = self.client.post(url, {'username': 'badadmin', 'password': 'WrongPassword'})
            self.assertNotEqual(resp.status_code, 429)
        blocked_resp = self.client.post(url, {'username': 'badadmin', 'password': 'WrongPassword'})
        self.assertEqual(blocked_resp.status_code, 429)

    def test_use_mysql_unreachable_raises_instead_of_sqlite_fallback(self):
        import os, subprocess, sys
        env = os.environ.copy()
        env['USE_MYSQL'] = 'True'
        env['DB_HOST'] = '127.0.0.1'
        env['DB_PORT'] = '1'  # closed port
        env['DEBUG'] = 'True'
        proc = subprocess.run(
            [sys.executable, '-c', 'import config.settings'],
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('ImproperlyConfigured', proc.stderr)
        self.assertIn('USE_MYSQL is enabled', proc.stderr)
