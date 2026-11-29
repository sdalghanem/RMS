from django.test import TestCase
from django.urls import reverse
from Management.forms import BeneficiaryCreateForm
from Accounting.forms import SponsorFullNameCreateForm
from Management import test_recovered_navigation as fixtures


class FullNameTests(TestCase):
    setUpTestData = classmethod(fixtures.InterfaceTests.setUpTestData.__func__)

    def test_name_parts_are_saved(self):
        for i, (name, expected) in enumerate([
            ("أحمد حدادي", ("أحمد", "", "", "حدادي")),
            ("أحمد محمد حدادي", ("أحمد", "محمد", "", "حدادي")),
            ("  أحمد   محمد أحمد حدادي  ", ("أحمد", "محمد", "أحمد", "حدادي")),
        ]):
            with self.subTest(name=name):
                form = BeneficiaryCreateForm({
                    "full_name": name, "first_name": "ignored",
                    "type_disease": "none", "housing_fee": "0", "number_of_beneficiary_in_family": "1",
                    "gender": "male", "national_number": "800000000" + str(i),
                })
                self.assertTrue(form.is_valid(), form.errors)
                b = form.save()
                self.assertEqual((b.first_name, b.father_name, b.grand_name, b.last_name), expected)
                form = SponsorFullNameCreateForm({
                    "full_name": name, "email": "new" + str(i) + "@example.invalid",
                    "phone": "051000000" + str(i), "national_number": "700000000" + str(i),
                })
                self.assertTrue(form.is_valid(), form.errors)
                u = form.save()
                self.assertEqual((u.first_name, u.profile.father_name, u.profile.grandpa_name, u.last_name), expected)

    def test_invalid_names_rejected(self):
        for cls in (BeneficiaryCreateForm, SponsorFullNameCreateForm):
            for name in ("", "أحمد", "أ ب ج د ه"):
                form = cls({"full_name": name})
                self.assertFalse(form.is_valid())
                self.assertIn("full_name", form.errors)

    def test_create_pages_and_endpoint(self):
        self.client.force_login(self.users["system_admin"])
        response = self.client.get(reverse("Management:beneficiary_create"))
        self.assertContains(response, 'name="full_name"')
        self.assertNotContains(response, 'name="first_name"')
        response = self.client.post(reverse("Accounting:sponsor_quick_create"), {
            "full_name": "سعد محمد الغربي", "email": "created@example.invalid",
            "phone": "0520000000", "national_number": "6000000000",
        })
        self.assertEqual(response.status_code, 200, response.content)
