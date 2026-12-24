
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.audit_logs.models import AuditLog


class AdminPortalTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.admin_role = Role.objects.create(role_name="Admin")
        cls.student_role = Role.objects.create(role_name="Student")
        cls.staff_role = Role.objects.create(role_name="Staff")

        cls.admin = User.objects.create_user(
            email="admin@example.com",
            password="Strong-Test-Pass-123!",
            full_name="Test Admin",
            role=cls.admin_role,
            is_staff=True,
        )

        cls.student = User.objects.create_user(
            email="student@example.com",
            password="Strong-Test-Pass-123!",
            full_name="Test Student",
            student_id="STU001",
            role=cls.student_role,
        )

    def test_admin_can_open_dashboard(self):
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("admin_portal:dashboard")
        )

        self.assertEqual(response.status_code, 200)

    def test_student_cannot_open_admin_dashboard(self):
        self.client.force_login(self.student)

        response = self.client.get(
            reverse("admin_portal:dashboard")
        )

        self.assertEqual(response.status_code, 403)

    def test_anonymous_user_redirected_to_login(self):
        response = self.client.get(
            reverse("admin_portal:dashboard")
        )

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('admin_portal:dashboard')}",
        )

    def test_admin_can_create_staff_account(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("admin_portal:user_create"),
            {
                "full_name": "New Staff",
                "email": "staff@example.com",
                "student_id": "",
                "role": self.staff_role.pk,
                "is_active": "on",
                "password1": "Staff-Password-123!",
                "password2": "Staff-Password-123!",
            },
        )

        self.assertRedirects(
            response,
            reverse("admin_portal:users")
        )

        created = User.objects.get(email="staff@example.com")

        self.assertEqual(created.role.role_name, "Staff")
        self.assertTrue(created.check_password("Staff-Password-123!"))
        self.assertTrue(
            AuditLog.objects.filter(
                action="ADMIN_USER_CREATED"
            ).exists()
        )

    def test_student_cannot_create_user(self):
        self.client.force_login(self.student)

        response = self.client.get(
            reverse("admin_portal:user_create")
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_can_filter_users_by_role(self):
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("admin_portal:users"),
            {"role": "Student"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Student")
        self.assertNotContains(response, "<td>Test Admin</td>", html=True)

    def test_admin_cannot_remove_own_admin_role(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                "admin_portal:user_edit",
                args=[self.admin.user_id],
            ),
            {
                "full_name": self.admin.full_name,
                "email": self.admin.email,
                "student_id": "",
                "role": self.student_role.pk,
                "is_active": "on",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.admin.refresh_from_db()

        self.assertEqual(self.admin.role.role_name, "Admin")
