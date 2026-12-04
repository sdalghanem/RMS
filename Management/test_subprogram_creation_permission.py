from io import StringIO
from django.test import TestCase, Client
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.urls import reverse
from Management.models import Profile, MainProgram, SubProgram
from Accounting.models import FundEntry, AllocationHistory


class SubprogramCreationPermissionTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='accountant-test')
        Profile.objects.create(user=self.user, role='accountant', phone='0500000001', national_number='9900000001')
        self.main = MainProgram.objects.create(name='تعليمي تجريبي', total_donation_amount=0)
        self.url = reverse('Management:subprogram_create')+'?main_program='+str(self.main.pk)
        self.client.force_login(self.user)

    def grant(self, apply=True):
        call_command('grant_accountant_subprogram', apply=apply, stdout=StringIO())

    def test_permission_repairs_get_and_post_without_financial_entries(self):
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.grant()
        self.assertEqual(self.client.get(self.url).status_code, 200)
        response = self.client.post(self.url, {'main_program':self.main.pk,'name':'فرعي تجريبي','description':''})
        self.assertEqual(response.status_code, 302)
        child = SubProgram.objects.get(name='فرعي تجريبي')
        self.assertEqual(child.main_program_id,self.main.pk)
        self.assertEqual(child.allocated_amount,0)
        self.assertFalse(FundEntry.objects.exists())
        self.assertFalse(AllocationHistory.objects.exists())

    def test_dry_run_and_idempotency_preserve_other_groups_and_permissions(self):
        group = Group.objects.get(name='accountant')
        other = Permission.objects.get(content_type__app_label='Management',codename='view_mainprogram')
        group.permissions.add(other)
        baseline = {g.pk:set(g.permissions.values_list('pk',flat=True)) for g in Group.objects.all()}
        self.grant(False)
        self.assertEqual(set(group.permissions.values_list('pk',flat=True)),baseline[group.pk])
        self.grant(); self.grant()
        expected = baseline[group.pk] | {Permission.objects.get(content_type__app_label='Management',codename='add_subprogram').pk}
        for g in Group.objects.all():
            self.assertEqual(set(g.permissions.values_list('pk',flat=True)),expected if g.pk==group.pk else baseline[g.pk])

    def test_other_roles_and_csrf_remain_protected(self):
        self.grant()
        for i,role in enumerate(('cashier','donor'),2):
            u=get_user_model().objects.create_user(username=role+'-test')
            Profile.objects.create(user=u,role=role,phone='050000000'+str(i),national_number='990000000'+str(i))
            self.client.force_login(u)
            self.assertEqual(self.client.get(self.url).status_code,403)
        secure=Client(enforce_csrf_checks=True);secure.force_login(self.user)
        self.assertEqual(secure.post(self.url,{'main_program':self.main.pk,'name':'رفض'}).status_code,403)
