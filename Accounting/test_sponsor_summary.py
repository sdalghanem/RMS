from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from Management.models import Profile, Beneficiary, BeneficiarySponsorHistory


class SponsorSummaryTests(TestCase):
    def test_repeated_beneficiary_counts_once_but_keeps_all_sponsorships(self):
        admin = get_user_model().objects.create_user(username='summary-admin')
        Profile.objects.create(user=admin, role='system_admin', phone='TEST-ADMIN', national_number='TEST-ADMIN')
        user = get_user_model().objects.create_user(username='summary-donor')
        donor = Profile.objects.create(user=user, role='donor', phone='TEST-DONOR', national_number='TEST-DONOR')
        self.client.force_login(admin)
        url = reverse('Accounting:sponsor_detail', args=[donor.pk])
        response = self.client.get(url)
        for key in ['beneficiary_count', 'sponsorship_count', 'active_count', 'expired_count']:
            self.assertEqual(response.context[key], 0)
        today = timezone.localdate()
        for i, periods in enumerate([[(-100,-30),(-10,10)], [(-90,-20),(20,40)]]):
            person = Beneficiary.objects.create(first_name='Test', last_name=str(i), gender='male', national_number='SUMMARY-%s' % i, education_level='p1')
            for start,end in periods:
                BeneficiarySponsorHistory.objects.create(beneficiary=person, donor=donor, start_date=today+timedelta(days=start), end_date=today+timedelta(days=end))
        before = list(BeneficiarySponsorHistory.objects.values())
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['beneficiary_count'], 2)
        self.assertEqual(response.context['sponsorship_count'], 4)
        self.assertEqual(response.context['active_count'], 1)
        self.assertEqual(response.context['expired_count'], 2)
        self.assertEqual(response.context['pending_count'], 1)
        self.assertEqual(len(response.context['results']), 4)
        self.assertContains(response, 'المستفيدون دون تكرار')
        self.assertContains(response, 'إجمالي الكفالات')
        self.assertEqual(before, list(BeneficiarySponsorHistory.objects.values()))
