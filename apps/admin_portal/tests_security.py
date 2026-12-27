from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.audit_logs.models import AuditLog

GOOD = "Strong-Test-Pass-123!"


class SecurityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin_role = Role.objects.create(role_name="Admin")
        student_role = Role.objects.create(role_name="Student")
        cls.admin = User.objects.create_user(email="admin@example.com", password=GOOD, full_name="Admin", role=cls.admin_role)
        cls.student = User.objects.create_user(email="s@example.com", password=GOOD, full_name="Stu", role=student_role)

    def login(self, password):
        return self.client.post(reverse("accounts:login"), {"username": "admin@example.com", "password": password, "portal": "Admin", "consent": "on"})

    def test_lockout_after_five_failures(self):
        for _ in range(5):
            self.login("wrong")
        self.assertEqual(self.login(GOOD).status_code, 429)

    def test_access_denied_is_logged(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("admin_portal:users")).status_code, 403)
        self.assertTrue(AuditLog.objects.filter(action="ACCESS_DENIED").exists())

    def test_admin_cannot_create_weak_password(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("admin_portal:user_create"), {"full_name": "X", "email": "x@example.com", "role": self.admin_role.pk, "password1": "123", "password2": "123"})
        self.assertFalse(User.objects.filter(email="x@example.com").exists())

    def test_django_admin_is_disabled(self):
        self.assertEqual(self.client.get("/admin/").status_code, 404)
