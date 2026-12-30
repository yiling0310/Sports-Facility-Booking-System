from django.test import TestCase
from django.urls import reverse

from apps.audit_logs.models import AuditLog
from .models import Role, User


class AccountsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student_role = Role.objects.create(role_name="Student")
        cls.admin_role = Role.objects.create(role_name="Admin")
        cls.student = User.objects.create_user(
            email="student@example.com", password="Strong-Test-Pass-123!",
            full_name="Test Student", student_id="STU001", role=cls.student_role,
        )
        cls.admin = User.objects.create_user(
            email="admin@example.com", password="Strong-Test-Pass-123!",
            full_name="Test Admin", role=cls.admin_role, is_staff=True,
        )

    def test_password_is_hashed(self):
        self.assertNotEqual(self.student.password, "Strong-Test-Pass-123!")
        self.assertTrue(self.student.check_password("Strong-Test-Pass-123!"))

    def test_registration_page_is_available(self):
        self.assertEqual(self.client.get(reverse("accounts:register")).status_code, 200)

    def test_registration_assigns_student_role_and_hashes_password(self):
        response = self.client.post(reverse("accounts:register"), {
            "full_name": "New Student", "email": "new@example.com",
            "student_id": "STU002", "password1": "Safe-Password-123!",
            "password2": "Safe-Password-123!", "consent": "on",
        })
        self.assertRedirects(response, reverse("accounts:login"))
        created = User.objects.get(email="new@example.com")
        self.assertEqual(created.role.role_name, "Student")
        self.assertTrue(created.check_password("Safe-Password-123!"))
        self.assertTrue(AuditLog.objects.filter(action="STUDENT_REGISTERED").exists())

    def test_registration_requires_consent_and_safe_password(self):
        data = {"full_name": "Weak Person", "email": "weak@example.com", "student_id": "STU009",
                "password1": "Safe-Password-123!", "password2": "Safe-Password-123!"}
        self.client.post(reverse("accounts:register"), data)
        data.update(consent="on", password1="Weak-Person-123!", password2="Weak-Person-123!")
        self.client.post(reverse("accounts:register"), data)
        self.assertFalse(User.objects.filter(email="weak@example.com").exists())

    def test_duplicate_email_is_rejected(self):
        response = self.client.post(reverse("accounts:register"), {
            "full_name": "Another Student", "email": "student@example.com",
            "student_id": "STU002", "password1": "Safe-Password-123!",
            "password2": "Safe-Password-123!", "consent": "on",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(email__iexact="student@example.com").count(), 1)

    def test_duplicate_student_id_is_rejected(self):
        response = self.client.post(reverse("accounts:register"), {
            "full_name": "Another Student", "email": "another@example.com",
            "student_id": "STU001", "password1": "Safe-Password-123!",
            "password2": "Safe-Password-123!", "consent": "on",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email="another@example.com").exists())

    def test_login_uses_email_and_writes_audit_log(self):
        response = self.client.post(reverse("accounts:login"), {
            "username": "student@example.com", "password": "Strong-Test-Pass-123!", "consent": "on",
        })
        self.assertRedirects(response, reverse("accounts:dashboard"), fetch_redirect_response=False)
        self.assertTrue(AuditLog.objects.filter(action="USER_LOGIN").exists())

    def test_login_requires_consent(self):
        self.client.post(reverse("accounts:login"), {
            "username": "student@example.com", "password": "Strong-Test-Pass-123!",
        })
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_home_redirects_to_login(self):
        response = self.client.get("/")
        self.assertRedirects(response, reverse("accounts:login"))
