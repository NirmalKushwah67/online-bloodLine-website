from datetime import timedelta
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from users.models import User
from blood_requests.models import BloodRequest, RequestResponse
from .models import DonorProfile


class DonorEligibilityTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.today = timezone.localdate()
        self.requester = User.objects.create_user(
            username='elig_requester',
            password='Password123!',
            user_type='REQUESTER',
            city='Indore',
        )
        self.blood_req = BloodRequest.objects.create(
            requester=self.requester,
            patient_name='Elig Patient',
            blood_group='O+',
            units_required=1,
            hospital_name='Indore Hospital (Demo)',
            city='Indore',
            address='Demo Road',
            urgency='HIGH',
            required_date=self.today + timedelta(days=2),
            contact_name='Requester',
            contact_phone='+91 90000 11111',
        )

    def _make_donor(self, username, gender, days_ago, is_available=True):
        user = User.objects.create_user(
            username=username,
            first_name=username,
            password='Password123!',
            user_type='DONOR',
            blood_group='O+',
            city='Indore',
        )
        dp, _ = DonorProfile.objects.get_or_create(
            user=user,
            defaults={'blood_group': 'O+', 'city': 'Indore'},
        )
        dp.gender = gender
        dp.is_available = is_available
        dp.last_donation_date = self.today - timedelta(days=days_ago) if days_ago is not None else None
        dp.save()
        return user, dp

    def test_male_gap_day_89_and_90(self):
        _, dp_89 = self._make_donor('male_89', 'M', 89)
        _, dp_90 = self._make_donor('male_90', 'M', 90)

        self.assertFalse(dp_89.is_eligible_by_gap)
        self.assertFalse(dp_89.can_donate)
        self.assertEqual(dp_89.next_eligible_date, self.today + timedelta(days=1))

        self.assertTrue(dp_90.is_eligible_by_gap)
        self.assertTrue(dp_90.can_donate)
        self.assertEqual(dp_90.next_eligible_date, self.today)

    def test_female_other_blank_gap_day_119_and_120(self):
        for gender_val in ('F', 'O', ''):
            _, dp_119 = self._make_donor(f'g_{gender_val or "blank"}_119', gender_val, 119)
            _, dp_120 = self._make_donor(f'g_{gender_val or "blank"}_120', gender_val, 120)

            self.assertFalse(dp_119.is_eligible_by_gap, f'Expected ineligible at 119d for gender={gender_val!r}')
            self.assertEqual(dp_119.next_eligible_date, self.today + timedelta(days=1))

            self.assertTrue(dp_120.is_eligible_by_gap, f'Expected eligible at 120d for gender={gender_val!r}')
            self.assertEqual(dp_120.next_eligible_date, self.today)

    def test_search_lists_eligible_first_and_shows_disclaimer(self):
        _, ineligible = self._make_donor('inelig_male', 'M', 89)
        _, eligible = self._make_donor('elig_female', 'F', 120)

        resp = self.client.get(reverse('donors:search'))
        self.assertEqual(resp.status_code, 200)
        donors_list = list(resp.context['page_obj'])
        self.assertEqual(donors_list[0].pk, eligible.pk)
        self.assertEqual(donors_list[1].pk, ineligible.pk)
        self.assertContains(resp, 'Eligible')
        next_str = ineligible.next_eligible_date.strftime('%d %b %Y')
        self.assertContains(resp, f'Not eligible until {next_str}')
        self.assertContains(resp, 'Final eligibility is decided by the hospital or blood bank after screening.')

    def test_detail_shows_eligibility_and_disclaimer(self):
        _, dp_119 = self._make_donor('detail_f_119', 'F', 119)
        resp = self.client.get(reverse('donors:donor_detail', args=[dp_119.pk]))
        next_str = dp_119.next_eligible_date.strftime('%d %b %Y')
        self.assertContains(resp, f'Not eligible until {next_str}')
        self.assertContains(resp, 'Final eligibility is decided by the hospital or blood bank after screening.')

    def test_new_offer_blocked_during_cooldown(self):
        user_89, dp_89 = self._make_donor('offer_blocked_m89', 'M', 89)
        self.client.force_login(user_89)

        # Detail page hides form and displays cooldown notice
        detail_resp = self.client.get(reverse('blood_requests:detail', args=[self.blood_req.pk]))
        next_str = dp_89.next_eligible_date.strftime('%d %b %Y')
        self.assertContains(detail_resp, f'Not eligible until {next_str}')

        # Server-side POST is blocked and creates no RequestResponse
        self.client.post(
            reverse('blood_requests:respond', args=[self.blood_req.pk]),
            {'message': 'Trying to donate early'},
            follow=True,
        )
        self.assertFalse(RequestResponse.objects.filter(blood_request=self.blood_req, donor=user_89).exists())

    def test_accepting_offer_blocked_if_donor_no_longer_eligible(self):
        user, dp = self._make_donor('accept_blocked_f119', 'F', 120)
        offer = RequestResponse.objects.create(
            blood_request=self.blood_req,
            donor=user,
            message='Ready to help',
            status='OFFERED',
        )
        # Donor becomes ineligible (donated elsewhere 119 days ago)
        dp.last_donation_date = self.today - timedelta(days=119)
        dp.save(update_fields=['last_donation_date'])

        self.client.force_login(self.requester)
        self.client.post(
            reverse('blood_requests:update_response_status', args=[self.blood_req.pk, offer.pk, 'ACCEPTED'])
        )
        offer.refresh_from_db()
        self.assertEqual(offer.status, 'OFFERED')

    def test_donor_form_preserves_hospital_and_admin_roles(self):
        adult_dob = (self.today - timedelta(days=365 * 26)).isoformat()
        for role in ('HOSPITAL', 'ADMIN'):
            u = User.objects.create_user(
                username=f'role_keep_{role.lower()}',
                password='Password123!',
                user_type=role,
                city='Indore',
            )
            self.client.force_login(u)
            resp = self.client.post(reverse('donors:register_donor'), {
                'blood_group': 'O+',
                'gender': 'M',
                'date_of_birth': adult_dob,
                'city': 'Indore',
                'address': 'Demo Area',
                'is_available': 'on',
            })
            self.assertEqual(resp.status_code, 302)
            u.refresh_from_db()
            self.assertEqual(u.user_type, role)

    def test_donor_form_rejects_future_last_donation_date(self):
        u = User.objects.create_user(
            username='future_last_don',
            password='Password123!',
            user_type='DONOR',
            city='Indore',
        )
        self.client.force_login(u)
        resp = self.client.post(reverse('donors:register_donor'), {
            'blood_group': 'O+',
            'gender': 'M',
            'date_of_birth': (self.today - timedelta(days=365 * 25)).isoformat(),
            'city': 'Indore',
            'last_donation_date': (self.today + timedelta(days=1)).isoformat(),
            'is_available': 'on',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Last donation date cannot be in the future.')
        self.assertFalse(DonorProfile.objects.filter(user=u).exists())
