from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from Management.models import Profile, Beneficiary, BeneficiarySponsorHistory


class BeneficiarySponsorDisplayTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username='display-admin')
        Profile.objects.create(user=user, role='system_admin', national_number='DISPLAY-ADMIN', phone='TEST-ADMIN')
        self.client.force_login(user)
        self.person = Beneficiary.objects.create(first_name='Display', last_name='Test', gender='male', national_number='TEST-DISPLAY', education_level='p1')
        self.today = timezone.localdate()
        self.donors = []
        for i in range(2):
            u = get_user_model().objects.create_user(username='display-donor-%s' % i, first_name='Sponsor%s' % i)
            self.donors.append(Profile.objects.create(user=u, role='donor', national_number='DISPLAY-DONOR-%s' % i, phone='TEST-DONOR-%s' % i))

    def history(self, donor, start, end):
        return BeneficiarySponsorHistory.objects.create(beneficiary=self.person, donor=self.donors[donor], start_date=self.today+timedelta(days=start), end_date=None if end is None else self.today+timedelta(days=end))

    def displayed(self):
        response = self.client.get(reverse('Management:beneficiaries_list'))
        self.assertEqual(response.status_code, 200)
        return response, list(response.context['page_obj'])[0]

    def test_expired_uses_latest_end_date_and_preserves_history(self):
        self.history(0, -100, -30)
        latest = self.history(1, -120, -1)
        before = list(BeneficiarySponsorHistory.objects.values())
        response, row = self.displayed()
        self.assertEqual(row.display_sponsor_history.pk, latest.pk)
        self.assertTrue(row.display_sponsorship_expired)
        self.assertContains(response, 'كفالة منتهية')
        self.assertContains(response, 'Sponsor1')
        self.assertContains(response, latest.end_date.isoformat())
        self.assertEqual(before, list(BeneficiarySponsorHistory.objects.values()))

    def test_current_precedes_expired_including_end_today(self):
        self.history(0, -60, -1)
        current = self.history(1, -10, 0)
        response, row = self.displayed()
        self.assertEqual(row.display_sponsor_history.pk, current.pk)
        self.assertFalse(row.display_sponsorship_expired)
        self.assertContains(response, 'كفالة سارية')

    def test_open_ended_history_is_current(self):
        current = self.history(0, -10, None)
        _, row = self.displayed()
        self.assertEqual(row.display_sponsor_history.pk, current.pk)
        self.assertFalse(row.display_sponsorship_expired)

    def test_no_history_or_future_only_is_not_expired(self):
        for future in [False, True]:
            if future:
                self.history(0, 5, 30)
            response, row = self.displayed()
            self.assertIsNone(row.display_sponsor_history)
            self.assertFalse(row.display_sponsorship_expired)
            self.assertContains(response, 'غير مكفول')
