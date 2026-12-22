from django.test import TestCase, Client
from django.urls import reverse

from users.models import User, BLOOD_GROUP_CHOICES
from .forms import stock_field_name
from .models import Hospital, BloodStock


class HospitalStockDashboardTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.dashboard_url = reverse('hospitals:stock_dashboard')
        self.hospital_a = Hospital.objects.create(
            name='Indore Blood Bank (Demo)',
            hospital_type='BLOOD_BANK',
            city='Indore',
            state='Madhya Pradesh',
            address='Demo Address A',
            contact_phone='+91 00000 00001',
        )
        self.hospital_b = Hospital.objects.create(
            name='Ujjain Blood Bank (Demo)',
            hospital_type='BLOOD_BANK',
            city='Ujjain',
            state='Madhya Pradesh',
            address='Demo Address B',
            contact_phone='+91 00000 00002',
        )
        self.hospital_user = User.objects.create_user(
            username='hosp_staff_a',
            password='Password123!',
            user_type='HOSPITAL',
            hospital=self.hospital_a,
            city='Indore',
        )
        self.unlinked_hospital_user = User.objects.create_user(
            username='hosp_unlinked',
            password='Password123!',
            user_type='HOSPITAL',
            city='Indore',
        )
        self.donor_user = User.objects.create_user(
            username='normal_donor',
            password='Password123!',
            user_type='DONOR',
            city='Indore',
        )
        self.admin_user = User.objects.create_user(
            username='staff_admin',
            password='Password123!',
            user_type='ADMIN',
            is_staff=True,
            city='Indore',
        )
        # Seed initial stock for hospital_b so we can verify it stays untouched
        self.stock_b_o_pos = BloodStock.objects.create(
            hospital=self.hospital_b,
            blood_group='O+',
            units_available=7,
        )

    def _valid_payload(self, units_map=None):
        units_map = units_map or {}
        return {
            stock_field_name(code): units_map.get(code, 0)
            for code, _ in BLOOD_GROUP_CHOICES
        }

    def test_permissions_non_hospital_blocked(self):
        # Anonymous redirected to login
        anon_resp = self.client.get(self.dashboard_url)
        self.assertEqual(anon_resp.status_code, 302)
        self.assertIn(reverse('users:login'), anon_resp.url)

        # Donor and non-HOSPITAL staff get 403
        for user in (self.donor_user, self.admin_user):
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.dashboard_url).status_code, 403)
            self.assertEqual(self.client.post(self.dashboard_url, self._valid_payload()).status_code, 403)

    def test_unlinked_hospital_user_sees_notice(self):
        self.client.force_login(self.unlinked_hospital_user)
        resp = self.client.get(self.dashboard_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'No Linked Hospital or Blood Bank')
        self.assertNotContains(resp, 'Save Stock Updates')

    def test_hospital_user_updates_only_own_linked_hospital_all_8_groups(self):
        self.client.force_login(self.hospital_user)
        # Opening dashboard must NOT create BloodStock rows
        get_resp = self.client.get(self.dashboard_url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertEqual(BloodStock.objects.filter(hospital=self.hospital_a).count(), 0)

        payload = self._valid_payload({
            'A+': 5, 'A-': 1, 'B+': 8, 'B-': 2,
            'AB+': 3, 'AB-': 0, 'O+': 12, 'O-': 4,
        })
        # Attempt to tamper target hospital id
        payload['hospital'] = self.hospital_b.pk
        payload['hospital_id'] = self.hospital_b.pk

        post_resp = self.client.post(self.dashboard_url, payload, follow=True)
        self.assertEqual(post_resp.status_code, 200)
        self.assertEqual(BloodStock.objects.filter(hospital=self.hospital_a).count(), 8)
        self.assertEqual(BloodStock.objects.get(hospital=self.hospital_a, blood_group='O+').units_available, 12)
        self.assertEqual(BloodStock.objects.get(hospital=self.hospital_a, blood_group='A+').units_available, 5)
        self.assertEqual(BloodStock.objects.get(hospital=self.hospital_a, blood_group='AB-').units_available, 0)

        # Hospital B must remain untouched
        self.stock_b_o_pos.refresh_from_db()
        self.assertEqual(self.stock_b_o_pos.units_available, 7)

    def test_opening_dashboard_and_saving_unchanged_do_not_change_last_updated(self):
        from datetime import timedelta
        from django.utils import timezone

        stock_o = BloodStock.objects.create(
            hospital=self.hospital_a, blood_group='O+', units_available=4
        )
        old_ts = timezone.now() - timedelta(days=2)
        BloodStock.objects.filter(pk=stock_o.pk).update(last_updated=old_ts)

        self.client.force_login(self.hospital_user)
        # GET does not create other rows or change O+ last_updated
        self.client.get(self.dashboard_url)
        self.assertEqual(BloodStock.objects.filter(hospital=self.hospital_a).count(), 1)
        stock_o.refresh_from_db()
        self.assertEqual(stock_o.last_updated, old_ts)

        # Invalid POST does not create rows or change O+ last_updated
        self.client.post(self.dashboard_url, self._valid_payload({'O+': -5}))
        self.assertEqual(BloodStock.objects.filter(hospital=self.hospital_a).count(), 1)
        stock_o.refresh_from_db()
        self.assertEqual(stock_o.last_updated, old_ts)

        # Valid POST keeping O+ = 4 creates missing rows without bumping O+ last_updated
        self.client.post(self.dashboard_url, self._valid_payload({'O+': 4, 'A+': 2}))
        stock_o.refresh_from_db()
        self.assertEqual(stock_o.last_updated, old_ts)
        self.assertEqual(BloodStock.objects.get(hospital=self.hospital_a, blood_group='A+').units_available, 2)

    def test_rejects_negative_and_non_numeric_values(self):
        self.client.force_login(self.hospital_user)
        stock_o_pos = BloodStock.objects.create(
            hospital=self.hospital_a, blood_group='O+', units_available=6
        )

        for bad_value in ('-1', 'abc', '2.5', ''):
            payload = self._valid_payload({'O+': bad_value})
            resp = self.client.post(self.dashboard_url, payload)
            self.assertEqual(resp.status_code, 200)
            stock_o_pos.refresh_from_db()
            self.assertEqual(stock_o_pos.units_available, 6)

    def test_public_registration_still_blocks_hospital_and_ignores_hospital_link(self):
        resp = self.client.post(reverse('users:register'), {
            'username': 'fake_hosp_user',
            'first_name': 'Fake',
            'last_name': 'Hospital',
            'email': 'fakehosp@example.com',
            'phone_number': '9876543210',
            'user_type': 'HOSPITAL',
            'hospital': self.hospital_a.pk,
            'blood_group': 'O+',
            'city': 'Indore',
            'password': 'Zx9!kLm2@pQ7',
            'confirm_password': 'Zx9!kLm2@pQ7',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(username='fake_hosp_user').exists())

        # Profile update cannot link hospital or change user_type
        self.client.force_login(self.donor_user)
        self.client.post(reverse('users:profile'), {
            'first_name': 'Normal',
            'last_name': 'Donor',
            'email': 'donor@example.com',
            'user_type': 'HOSPITAL',
            'hospital': self.hospital_a.pk,
        })
        self.donor_user.refresh_from_db()
        self.assertEqual(self.donor_user.user_type, 'DONOR')
        self.assertIsNone(self.donor_user.hospital)

    def test_public_pages_show_stock_last_updated_and_confirmation_note(self):
        BloodStock.objects.create(
            hospital=self.hospital_a,
            blood_group='O+',
            units_available=9,
        )
        for url in (
            reverse('hospitals:detail', args=[self.hospital_a.pk]),
            reverse('hospitals:list'),
            reverse('hospitals:centers'),
        ):
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, 'Last updated')
            self.assertContains(resp, 'Call to confirm availability')
            self.assertContains(resp, '9')
