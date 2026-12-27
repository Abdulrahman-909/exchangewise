from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse

from apps.accounts.admin import CustomUserAdmin


User = get_user_model()


class AdminSessionSecurityTests(TestCase):

    def setUp(self):

        self.actor = User.objects.create_superuser(
            username="audit_admin",
            password="AuditAdminPassword123!",
            role="owner",
        )

        self.target = User.objects.create_user(
            username="audit_target",
            password="AuditTargetPassword123!",
            role="cashier",
        )

        self.user_admin = CustomUserAdmin(User, admin.site)

        self.request = RequestFactory().post("/admin/")
        self.request.user = self.actor

        self.client = Client()
        self.client.force_login(self.target)

        self.url = reverse("accounts:me")

        self.assertEqual(
            self.client.get(self.url).status_code,
            200,
        )

    def change_user(self, field, value):

        user = User.objects.get(pk=self.target.pk)

        setattr(user, field, value)

        self.user_admin.save_model(
            self.request,
            user,
            None,
            change=True,
        )

    def test_admin_role_change_invalidates_session(self):

        self.change_user("role", "viewer")

        self.assertEqual(
            self.client.get(self.url).status_code,
            403,
        )

    def test_admin_reactivation_cannot_restore_old_session(self):

        self.change_user("is_active", False)
        self.change_user("is_active", True)

        self.assertEqual(
            self.client.get(self.url).status_code,
            403,
        )

    def test_staff_change_invalidates_session(self):

        self.change_user("is_staff", True)

        self.assertEqual(
            self.client.get(self.url).status_code,
            403,
        )

    def test_superuser_change_invalidates_session(self):

        self.change_user("is_superuser", True)

        self.assertEqual(
            self.client.get(self.url).status_code,
            403,
        )

    def test_stale_admin_save_preserves_security_changes(self):

        from types import SimpleNamespace

        stale = User.objects.get(pk=self.target.pk)

        current = User.objects.get(pk=self.target.pk)
        current.role = "viewer"
        current.session_revision += 1
        current.set_password("NewAuditPassword456!")
        current.save()

        stale.first_name = "Updated"

        self.user_admin.save_model(
            self.request,
            stale,
            SimpleNamespace(changed_data=["first_name"]),
            change=True,
        )

        stale.refresh_from_db()

        self.assertEqual(stale.role, "viewer")
        self.assertEqual(stale.session_revision, 1)
        self.assertTrue(stale.check_password("NewAuditPassword456!"))
        self.assertEqual(stale.first_name, "Updated")

    def submit_admin_permissions(self, **changes):

        admin_client = Client()
        admin_client.force_login(self.actor)

        user = User.objects.get(pk=self.target.pk)

        data = {
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "phone_number": user.phone_number,
            "role": user.role,
            "is_active": "on",
            "date_joined_0": user.date_joined.strftime("%Y-%m-%d"),
            "date_joined_1": user.date_joined.strftime("%H:%M:%S"),
            "_save": "Save",
        }

        data.update(changes)

        response = admin_client.post(
            reverse(
                "admin:accounts_user_change",
                args=[user.pk],
            ),
            data,
        )

        self.assertEqual(response.status_code, 302)

    def test_admin_group_change_invalidates_session(self):

        from django.contrib.auth.models import Group

        group = Group.objects.create(name="Audit Group")

        self.submit_admin_permissions(groups=[group.pk])

        self.assertTrue(
            self.target.groups.filter(pk=group.pk).exists()
        )

        self.assertEqual(
            self.client.get(self.url).status_code,
            403,
        )

    def test_admin_permission_change_invalidates_session(self):

        from django.contrib.auth.models import Permission

        permission = Permission.objects.get(
            content_type__app_label="accounts",
            codename="view_user",
        )

        self.submit_admin_permissions(
            user_permissions=[permission.pk],
        )

        self.assertTrue(
            self.target.user_permissions.filter(
                pk=permission.pk
            ).exists()
        )

        self.assertEqual(
            self.client.get(self.url).status_code,
            403,
        )

    def test_admin_profile_change_preserves_session(self):

        self.change_user("first_name", "Updated")

        self.assertEqual(
            self.client.get(self.url).status_code,
            200,
        )
