from datetime import timedelta
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from users.models import User
from donors.models import DonorProfile, DonationRecord
from .models import BloodRequest, RequestResponse


class RequestResponseFlowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.requester = User.objects.create_user(
            username='req_owner',
            first_name='Req',
            last_name='Owner',
            password='Password123!',
            user_type='REQUESTER',
            phone_number='+91 90000 11111',
            city='Indore',
        )
        self.donor = User.objects.create_user(
            username='donor_one',
            first_name='Donor',
            last_name='One',
            password='Password123!',
            user_type='DONOR',
            blood_group='O+',
            phone_number='+91 90000 22222',
            city='Indore',
        )
        self.donor_profile = DonorProfile.objects.create(
            user=self.donor,
            blood_group='O+',
            gender='M',
            city='Indore',
            date_of_birth=timezone.localdate() - timedelta(days=365 * 25),
            is_available=True,
        )
        self.other_user = User.objects.create_user(
            username='other_user',
            first_name='Other',
            last_name='User',
            password='Password123!',
            user_type='DONOR',
            phone_number='+91 90000 33333',
            city='Indore',
        )
        self.staff_user = User.objects.create_user(
            username='staff_other',
            password='Password123!',
            is_staff=True,
            city='Indore',
        )
        self.blood_req = BloodRequest.objects.create(
            requester=self.requester,
            patient_name='Sample Patient',
            blood_group='O+',
            units_required=1,
            hospital_name='Indore Hospital (Demo)',
            city='Indore',
            address='Demo Road',
            urgency='HIGH',
            required_date=timezone.localdate() + timedelta(days=3),
            contact_name='Req Owner',
            contact_phone='+91 90000 11111',
        )
        self.offer = RequestResponse.objects.create(
            blood_request=self.blood_req,
            donor=self.donor,
            message='I can arrive by 5 PM.',
            status='OFFERED',
        )
        self.detail_url = reverse('blood_requests:detail', args=[self.blood_req.pk])

    def _status_url(self, new_status, req_pk=None, resp_pk=None):
        return reverse(
            'blood_requests:update_response_status',
            args=[req_pk or self.blood_req.pk, resp_pk or self.offer.pk, new_status],
        )

    def test_allowed_transitions_offered_to_accepted_to_completed(self):
        self.client.force_login(self.requester)
        self.client.post(self._status_url('ACCEPTED'))
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'ACCEPTED')

        self.client.post(self._status_url('COMPLETED'))
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'COMPLETED')

    def test_allowed_transition_offered_to_declined(self):
        self.client.force_login(self.requester)
        self.client.post(self._status_url('DECLINED'))
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'DECLINED')

    def test_disallowed_transitions_are_blocked(self):
        self.client.force_login(self.requester)

        # OFFERED -> COMPLETED not allowed
        self.client.post(self._status_url('COMPLETED'))
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'OFFERED')

        # OFFERED -> invalid status not allowed
        self.client.post(self._status_url('BOGUS'))
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'OFFERED')

        # DECLINED -> ACCEPTED / COMPLETED not allowed
        self.offer.status = 'DECLINED'
        self.offer.save(update_fields=['status'])
        self.client.post(self._status_url('ACCEPTED'))
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'DECLINED')

        # COMPLETED -> DECLINED / ACCEPTED not allowed
        self.offer.status = 'COMPLETED'
        self.offer.save(update_fields=['status'])
        self.client.post(self._status_url('DECLINED'))
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'COMPLETED')

    def test_permissions_post_only_and_owner_only(self):
        url = self._status_url('ACCEPTED')

        # Anonymous user redirected to login
        anon_resp = self.client.post(url)
        self.assertEqual(anon_resp.status_code, 302)
        self.assertIn(reverse('users:login'), anon_resp.url)

        # GET rejected with 405
        self.client.force_login(self.requester)
        self.assertEqual(self.client.get(url).status_code, 405)

        # Donor, unrelated user, and non-owner staff get 403
        for unauthorized in (self.donor, self.other_user, self.staff_user):
            self.client.force_login(unauthorized)
            resp = self.client.post(url)
            self.assertEqual(resp.status_code, 403)
            self.offer.refresh_from_db()
            self.assertEqual(self.offer.status, 'OFFERED')

    def test_cross_request_response_tampering_returns_404(self):
        other_req = BloodRequest.objects.create(
            requester=self.other_user,
            patient_name='Other Patient',
            blood_group='A+',
            units_required=1,
            hospital_name='Other Hospital (Demo)',
            city='Ujjain',
            address='Demo Road 2',
            urgency='MEDIUM',
            required_date=timezone.localdate() + timedelta(days=4),
            contact_name='Other User',
            contact_phone='+91 90000 33333',
        )
        self.client.force_login(self.other_user)
        resp = self.client.post(self._status_url('ACCEPTED', req_pk=other_req.pk, resp_pk=self.offer.pk))
        self.assertEqual(resp.status_code, 404)
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'OFFERED')

    def test_donor_phone_privacy_until_accepted(self):
        # While OFFERED, requester must NOT see donor's phone number
        self.client.force_login(self.requester)
        resp_offered = self.client.get(self.detail_url)
        self.assertContains(resp_offered, 'I can arrive by 5 PM.')
        self.assertNotContains(resp_offered, '+91 90000 22222')

        # While DECLINED, requester must NOT see donor's phone number
        self.offer.status = 'DECLINED'
        self.offer.save(update_fields=['status'])
        resp_declined = self.client.get(self.detail_url)
        self.assertNotContains(resp_declined, '+91 90000 22222')

        # Once ACCEPTED, requester DOES see donor's phone number
        self.offer.status = 'ACCEPTED'
        self.offer.save(update_fields=['status'])
        resp_accepted = self.client.get(self.detail_url)
        self.assertContains(resp_accepted, '+91 90000 22222')

        # Non-requester staff and anonymous users still do NOT see donor's phone on request page
        self.client.force_login(self.staff_user)
        self.assertNotContains(self.client.get(self.detail_url), '+91 90000 22222')
        self.client.logout()
        self.assertNotContains(self.client.get(self.detail_url), '+91 90000 22222')

        # Once COMPLETED, requester still sees donor's phone number
        self.offer.status = 'COMPLETED'
        self.offer.save(update_fields=['status'])
        self.client.force_login(self.requester)
        self.assertContains(self.client.get(self.detail_url), '+91 90000 22222')

    def test_donor_sees_own_offer_status_on_detail_and_dashboard(self):
        self.offer.status = 'ACCEPTED'
        self.offer.save(update_fields=['status'])

        self.client.force_login(self.donor)
        detail_resp = self.client.get(self.detail_url)
        self.assertContains(detail_resp, 'Accepted by Requester')
        self.assertNotContains(detail_resp, 'Accept Offer')
        self.assertNotContains(detail_resp, 'Mark Completed')

        dash_resp = self.client.get(reverse('users:dashboard'))
        self.assertContains(dash_resp, 'My Donation Offers')
        self.assertContains(dash_resp, 'Accepted by Requester')

    def test_donor_cannot_edit_message_after_accepted(self):
        self.offer.status = 'ACCEPTED'
        self.offer.save(update_fields=['status'])

        self.client.force_login(self.donor)
        self.client.post(
            reverse('blood_requests:respond', args=[self.blood_req.pk]),
            {'message': 'Changed after accept'},
        )
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.message, 'I can arrive by 5 PM.')

    def test_donor_detail_phone_privacy_rules(self):
        self.donor.email = 'donor_private@example.com'
        self.donor.save(update_fields=['email'])
        donor_profile, _ = DonorProfile.objects.get_or_create(
            user=self.donor,
            defaults={'blood_group': 'O+', 'city': 'Indore', 'address': 'Private Street 1'},
        )
        donor_detail_url = reverse('donors:donor_detail', args=[donor_profile.pk])

        # Anonymous cannot see phone, email, or address
        anon_resp = self.client.get(donor_detail_url)
        self.assertNotContains(anon_resp, '+91 90000 22222')
        self.assertNotContains(anon_resp, 'donor_private@example.com')

        # Unrelated logged-in user cannot see phone, email, or address
        self.client.force_login(self.other_user)
        other_resp = self.client.get(donor_detail_url)
        self.assertNotContains(other_resp, '+91 90000 22222')
        self.assertNotContains(other_resp, 'donor_private@example.com')

        # Requester with OFFERED offer cannot see phone
        self.client.force_login(self.requester)
        self.assertNotContains(self.client.get(donor_detail_url), '+91 90000 22222')

        # Requester with DECLINED offer cannot see phone
        self.offer.status = 'DECLINED'
        self.offer.save(update_fields=['status'])
        self.assertNotContains(self.client.get(donor_detail_url), '+91 90000 22222')

        # Requester with ACCEPTED offer CAN see phone
        self.offer.status = 'ACCEPTED'
        self.offer.save(update_fields=['status'])
        self.assertContains(self.client.get(donor_detail_url), '+91 90000 22222')

        # Requester with COMPLETED offer CAN see phone
        self.offer.status = 'COMPLETED'
        self.offer.save(update_fields=['status'])
        self.assertContains(self.client.get(donor_detail_url), '+91 90000 22222')

        # Donor owner and admin CAN see phone
        self.client.force_login(self.donor)
        self.assertContains(self.client.get(donor_detail_url), '+91 90000 22222')
        self.client.force_login(self.staff_user)
        self.assertContains(self.client.get(donor_detail_url), '+91 90000 22222')

        # Donor search and hospitals map API do not expose donor phone
        self.assertNotContains(self.client.get(reverse('donors:search')), '+91 90000 22222')
        self.assertNotContains(self.client.get(reverse('hospitals:api_json')), '+91 90000 22222')

    def test_completed_offer_creates_single_donation_record_and_keeps_request_active(self):
        donor_profile, _ = DonorProfile.objects.get_or_create(
            user=self.donor,
            defaults={'blood_group': 'O+', 'city': 'Indore', 'total_donations': 0},
        )
        donor_profile.total_donations = 2
        donor_profile.last_donation_date = timezone.localdate() - timedelta(days=150)
        donor_profile.save(update_fields=['total_donations', 'last_donation_date'])

        self.client.force_login(self.requester)
        self.client.post(self._status_url('ACCEPTED'))
        self.client.post(self._status_url('COMPLETED'))

        # Posting COMPLETED a second time must NOT double-count
        self.client.post(self._status_url('COMPLETED'))

        donor_profile.refresh_from_db()
        self.blood_req.refresh_from_db()
        self.assertEqual(donor_profile.total_donations, 3)
        self.assertEqual(donor_profile.last_donation_date, timezone.localdate())
        self.assertEqual(DonationRecord.objects.filter(donor=donor_profile).count(), 1)
        record = DonationRecord.objects.get(donor=donor_profile)
        self.assertEqual(record.status, 'COMPLETED')
        self.assertEqual(record.hospital_name, self.blood_req.hospital_name)
        # Parent request remains ACTIVE (Mark as Fulfilled is manual)
        self.assertEqual(self.blood_req.status, 'ACTIVE')

    def test_requester_contact_phone_privacy_rules(self):
        # Anonymous cannot see requester contact_phone
        self.assertNotContains(self.client.get(self.detail_url), '+91 90000 11111')

        # Unrelated logged-in user cannot see requester contact_phone
        self.client.force_login(self.other_user)
        other_resp = self.client.get(self.detail_url)
        self.assertNotContains(other_resp, '+91 90000 11111')
        self.assertContains(other_resp, 'Shown after your offer is accepted')

        # Donor with OFFERED offer cannot see requester contact_phone
        self.client.force_login(self.donor)
        self.assertNotContains(self.client.get(self.detail_url), '+91 90000 11111')

        # Donor with DECLINED offer cannot see requester contact_phone
        self.offer.status = 'DECLINED'
        self.offer.save(update_fields=['status'])
        self.assertNotContains(self.client.get(self.detail_url), '+91 90000 11111')

        # Donor with ACCEPTED offer CAN see requester contact_phone
        self.offer.status = 'ACCEPTED'
        self.offer.save(update_fields=['status'])
        self.assertContains(self.client.get(self.detail_url), '+91 90000 11111')

        # Donor with COMPLETED offer CAN see requester contact_phone
        self.offer.status = 'COMPLETED'
        self.offer.save(update_fields=['status'])
        self.assertContains(self.client.get(self.detail_url), '+91 90000 11111')

        # Requester owner and admin CAN see requester contact_phone
        self.client.force_login(self.requester)
        self.assertContains(self.client.get(self.detail_url), '+91 90000 11111')
        self.client.force_login(self.staff_user)
        self.assertContains(self.client.get(self.detail_url), '+91 90000 11111')

    def test_offer_requires_compatible_group_profile_active_and_not_past(self):
        # User without DonorProfile cannot offer (and none is auto-created)
        self.client.force_login(self.other_user)
        self.client.post(reverse('blood_requests:respond', args=[self.blood_req.pk]), {'message': 'Hi'})
        self.assertFalse(RequestResponse.objects.filter(blood_request=self.blood_req, donor=self.other_user).exists())
        self.assertFalse(DonorProfile.objects.filter(user=self.other_user).exists())

        # Incompatible blood group (A+ donor -> O+ recipient) blocked
        incompat_user = User.objects.create_user(
            username='a_pos_donor', password='Password123!', user_type='DONOR', city='Indore'
        )
        DonorProfile.objects.create(
            user=incompat_user,
            blood_group='A+',
            gender='M',
            city='Indore',
            date_of_birth=timezone.localdate() - timedelta(days=365 * 24),
        )
        self.client.force_login(incompat_user)
        self.client.post(reverse('blood_requests:respond', args=[self.blood_req.pk]), {'message': 'Can donate'})
        self.assertFalse(RequestResponse.objects.filter(blood_request=self.blood_req, donor=incompat_user).exists())

        # Compatible O- donor on AB+ active future request succeeds and does not say "notified"
        compat_user = User.objects.create_user(
            username='o_neg_donor', password='Password123!', user_type='DONOR', city='Indore'
        )
        DonorProfile.objects.create(
            user=compat_user,
            blood_group='O-',
            gender='F',
            city='Indore',
            date_of_birth=timezone.localdate() - timedelta(days=365 * 24),
        )
        ab_req = BloodRequest.objects.create(
            requester=self.requester,
            patient_name='AB Patient',
            blood_group='AB+',
            units_required=1,
            hospital_name='Indore Hospital (Demo)',
            city='Indore',
            address='Demo Road',
            urgency='HIGH',
            required_date=timezone.localdate() + timedelta(days=2),
            contact_name='Req Owner',
            contact_phone='+91 90000 11111',
        )
        self.client.force_login(compat_user)
        ok_resp = self.client.post(
            reverse('blood_requests:respond', args=[ab_req.pk]),
            {'message': 'O- universal donor ready'},
            follow=True,
        )
        self.assertTrue(RequestResponse.objects.filter(blood_request=ab_req, donor=compat_user).exists())
        self.assertNotContains(ok_resp, 'has been notified')

        # Past-date request blocks new offers
        past_req = BloodRequest.objects.create(
            requester=self.requester,
            patient_name='Past Patient',
            blood_group='O+',
            units_required=1,
            hospital_name='Indore Hospital (Demo)',
            city='Indore',
            address='Demo Road',
            urgency='HIGH',
            required_date=timezone.localdate() - timedelta(days=1),
            contact_name='Req Owner',
            contact_phone='+91 90000 11111',
        )
        self.client.post(reverse('blood_requests:respond', args=[past_req.pk]), {'message': 'Too late'})
        self.assertFalse(RequestResponse.objects.filter(blood_request=past_req, donor=compat_user).exists())

        # Cancelled request blocks new offers AND blocks accepting/completing existing offers
        self.blood_req.status = 'CANCELLED'
        self.blood_req.save(update_fields=['status'])
        self.client.post(reverse('blood_requests:respond', args=[self.blood_req.pk]), {'message': 'Cancelled req'})
        self.assertFalse(RequestResponse.objects.filter(blood_request=self.blood_req, donor=compat_user).exists())

        self.client.force_login(self.requester)
        self.client.post(self._status_url('ACCEPTED'))
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'OFFERED')

        self.offer.status = 'ACCEPTED'
        self.offer.save(update_fields=['status'])
        self.client.post(self._status_url('COMPLETED'))
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'ACCEPTED')

    def test_donor_cannot_complete_two_donations_in_one_gap(self):
        second_req = BloodRequest.objects.create(
            requester=self.requester,
            patient_name='Second Patient',
            blood_group='O+',
            units_required=1,
            hospital_name='Indore Hospital (Demo)',
            city='Indore',
            address='Demo Road',
            urgency='HIGH',
            required_date=timezone.localdate() + timedelta(days=3),
            contact_name='Req Owner',
            contact_phone='+91 90000 11111',
        )
        second_offer = RequestResponse.objects.create(
            blood_request=second_req,
            donor=self.donor,
            message='Also offered here',
            status='ACCEPTED',
        )
        self.offer.status = 'ACCEPTED'
        self.offer.save(update_fields=['status'])

        self.client.force_login(self.requester)
        # First completion succeeds
        self.client.post(self._status_url('COMPLETED'))
        self.offer.refresh_from_db()
        self.donor_profile.refresh_from_db()
        self.assertEqual(self.offer.status, 'COMPLETED')
        self.assertEqual(self.donor_profile.total_donations, 1)
        self.assertEqual(DonationRecord.objects.filter(donor=self.donor_profile).count(), 1)

        # Second completion within same gap MUST be blocked
        self.client.post(
            reverse('blood_requests:update_response_status', args=[second_req.pk, second_offer.pk, 'COMPLETED'])
        )
        second_offer.refresh_from_db()
        self.donor_profile.refresh_from_db()
        self.assertEqual(second_offer.status, 'ACCEPTED')
        self.assertEqual(self.donor_profile.total_donations, 1)
        self.assertEqual(DonationRecord.objects.filter(donor=self.donor_profile).count(), 1)
