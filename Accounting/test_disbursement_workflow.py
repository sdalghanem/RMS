from decimal import Decimal
from io import BytesIO
from unittest.mock import patch
from django.test import TestCase, Client
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from openpyxl import Workbook, load_workbook
from Accounting import tests as existing
from Accounting.models import SubProgramDisbursement, BeneficiarySupportEntry, FundEntry
from Accounting import services
from Management.models import Beneficiary

class DisbursementWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        existing.RepairTests.setUpTestData.__func__(cls)
        cls.second=Beneficiary.objects.create(first_name='Test',father_name='Father',grand_name='Grand',last_name='Second',gender='male',education_level='p1',national_number='2000000002')

    def setUp(self):
        self.client.force_login(self.users['accountant'])
        self.url=reverse('Accounting:subprogram_disburse_create')
        self.preview=reverse('Accounting:disbursement_import_preview')

    def payload(self, amounts=('399.90','0.10'), voucher='EXACT'):
        return {'sub_program':self.sub.pk,'voucher_number':voucher,'notes':'preserve me','beneficiary_ids[]':[self.beneficiary.pk,self.second.pk],'amounts[]':amounts}

    def upload(self, rows):
        book=Workbook(); sheet=book.active
        for row in rows:sheet.append(row)
        buf=BytesIO();book.save(buf)
        return SimpleUploadedFile('test.xlsx',buf.getvalue())

    def test_exact_balance_and_repeat_do_not_duplicate(self):
        before=services.get_fund_balance()
        self.assertEqual(self.client.post(self.url,self.payload()).status_code,302)
        self.assertEqual(services.get_sub_program_balance(self.sub),0)
        self.assertEqual(services.get_fund_balance(),before-Decimal('400'))
        self.assertEqual(BeneficiarySupportEntry.objects.count(),2)
        self.assertEqual(SubProgramDisbursement.objects.count(),1)
        response=self.client.post(self.url,self.payload())
        self.assertContains(response,'رقم سند الصرف مستخدم')
        self.assertEqual(SubProgramDisbursement.objects.count(),1)
        self.assertEqual(BeneficiarySupportEntry.objects.count(),2)

    def test_rejection_retains_fields_and_names(self):
        response=self.client.post(self.url,self.payload(('400','.01')))
        self.assertContains(response,'لم يتم تنفيذ الصرف')
        state=response.context['disbursement_state']
        self.assertEqual(state['voucher_number'],'EXACT')
        self.assertEqual(state['notes'],'preserve me')
        self.assertEqual(state['rows'][1]['name'],'Test Father Grand Second')
        self.assertEqual(state['rows'][1]['amount'],'.01')
        self.assertFalse(SubProgramDisbursement.objects.exists())

    def test_invalid_amounts_and_duplicate_people_rejected(self):
        for amount in ['0','-1','NaN','Infinity','0.001','abc']:
            self.client.post(self.url,self.payload((amount,'1')))
        data=self.payload();data['beneficiary_ids[]']=[self.second.pk,self.second.pk]
        self.client.post(self.url,data)
        self.assertFalse(SubProgramDisbursement.objects.exists())
        self.assertFalse(BeneficiarySupportEntry.objects.exists())

    def test_partial_spend_and_rollback_on_failure(self):
        self.client.post(self.url,self.payload(('10','20')))
        self.assertEqual(services.get_sub_program_balance(self.sub),370)
        counts=(SubProgramDisbursement.objects.count(),BeneficiarySupportEntry.objects.count(),FundEntry.objects.count())
        with patch('Accounting.services.create_support_entries',side_effect=ValueError('test failure')):
            response=self.client.post(self.url,self.payload(('1','1'),'FAIL'))
        self.assertContains(response,'test failure')
        self.assertEqual(counts,(SubProgramDisbursement.objects.count(),BeneficiarySupportEntry.objects.count(),FundEntry.objects.count()))
        self.assertEqual(services.get_sub_program_balance(self.sub),370)

    def test_workbook_preview_only_and_full_name(self):
        before=(Beneficiary.objects.count(),BeneficiarySupportEntry.objects.count(),FundEntry.objects.count())
        response=self.client.post(self.preview,{'file':self.upload([['رقم الهوية','المبلغ'],['2000000002','10.25'],['9999999999',1],['2000000001',1],['2000000001',2]])})
        self.assertEqual(response.status_code,200)
        data=response.json();self.assertEqual(data['matched'],1)
        self.assertEqual(data['rows'][0]['name'],'Test Father Grand Second')
        self.assertEqual(data['rows'][0]['amount'],'10.25')
        self.assertEqual(before,(Beneficiary.objects.count(),BeneficiarySupportEntry.objects.count(),FundEntry.objects.count()))

    def test_invalid_workbook_headers_formulas_and_amounts(self):
        self.assertEqual(self.client.post(self.preview,{'file':self.upload([['name'],['Test']])}).status_code,400)
        data=self.client.post(self.preview,{'file':self.upload([['رقم الهوية','المبلغ'],['=2000000002',1],['2000000001','-1'],['2000000002','=1+1']])}).json()
        self.assertEqual(data['matched'],0)
        self.assertEqual(self.client.get(self.preview).status_code,405)

    def test_template_and_permissions_and_csrf(self):
        url=reverse('Accounting:disbursement_import_template')
        response=self.client.get(url)
        book=load_workbook(BytesIO(response.content))
        self.assertEqual(book.active['A2'].number_format,'@');book.close()
        client=Client(enforce_csrf_checks=True);client.force_login(self.users['accountant'])
        self.assertEqual(client.post(self.preview,{}).status_code,403)
        for role in ['donor','cashier']:
            self.client.force_login(self.users[role])
            self.assertEqual(self.client.post(self.preview,{}).status_code,403)
            self.assertEqual(self.client.post(self.url,self.payload()).status_code,403)

    def test_import_ambiguous_normalized_identity_and_limits(self):
        # MySQL already forbids equivalent duplicate identities. Simulate an ambiguous legacy lookup.
        with patch('Accounting.disbursement_import.Beneficiary.objects.only') as lookup:
            lookup.return_value.iterator.return_value = [self.second, self.second]
            data=self.client.post(self.preview,{'file':self.upload([['رقم الهوية'],['2000000002']])}).json()
        self.assertEqual(data['matched'],0)
        self.assertIn('أكثر من سجل',data['rows'][0]['status'])
        self.assertEqual(self.client.post(self.preview,{'file':self.upload([['رقم الهوية']]+[['2000000001']]*2001)}).status_code,400)
        self.assertEqual(self.client.post(self.preview,{'file':SimpleUploadedFile('bad.xlsx',b'not a workbook')}).status_code,400)

    def test_success_keeps_program_selected_and_updates_balance(self):
        response=self.client.post(self.url,self.payload(('10','20')),follow=True)
        self.assertEqual(response.context['disbursement_state']['sub_program'],str(self.sub.pk))
        self.assertEqual(response.context['sub_program_data'][0]['balance'],'370.00')
        self.assertEqual(response.context['disbursement_state']['rows'],[])
