from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from .models import Role, User, UserRole


class PermissionTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.member = User.objects.create_user(email='m@example.com', username='m', password='S3cure-pass-123')
        self.admin = User.objects.create_user(email='a@example.com', username='a', password='S3cure-pass-123')
        self.role = Role.objects.create(name='System Admin', text_id='SystemAdmin')
        UserRole.objects.create(user=self.admin, role=self.role)

    def test_member_cannot_manage_users_or_roles(self):
        self.client.force_authenticate(self.member)
        for url in ['/api/accounts/users/', '/api/accounts/roles/', '/api/accounts/audit-logs/',
                    '/api/accounts/system-authorizations/']:
            self.assertEqual(self.client.get(url).status_code, 403, url)
        res = self.client.post(f'/api/accounts/users/{self.member.id}/assign_role/', {'role_id': str(self.role.id)})
        self.assertEqual(res.status_code, 403)
        self.assertFalse(self.member.user_roles.exists())

    def test_member_can_read_own_profile(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.get('/api/accounts/me/').status_code, 200)

    def test_admin_can_manage_users(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get('/api/accounts/users/').status_code, 200)

    def test_login_is_rate_limited(self):
        codes = [self.client.post('/api/accounts/login/', {'email': 'm@example.com', 'password': 'wrong'}).status_code
                 for _ in range(11)]
        self.assertEqual(codes[-1], 429)


@override_settings(AT_WEBHOOK_TOKEN='secret')
class WebhookTests(APITestCase):
    def test_token_is_required(self):
        self.assertEqual(self.client.post('/webhooks/sms/callback/').status_code, 403)
        self.assertEqual(self.client.post('/webhooks/sms/callback/?token=wrong').status_code, 403)
        self.assertEqual(self.client.post('/webhooks/sms/callback/?token=secret').status_code, 200)
