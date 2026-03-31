"""
Tests for authentication endpoints:
  - POST /api/v1/auth/register/
  - POST /api/v1/auth/token/   (JWT login)
  - GET  /api/v1/auth/me/
"""
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from apps.users.models import User
from apps.organizations.models import Organization


class RegisterViewTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = '/api/v1/auth/register/'

    def _payload(self, **kwargs):
        defaults = {
            'email': 'admin@acme.com',
            'password': 'Secret123!',
            'first_name': 'Alice',
            'last_name': 'Smith',
            'organization_name': 'Acme Corp',
            'role': 'Admin',
        }
        defaults.update(kwargs)
        return defaults

    def test_register_creates_user_and_org(self):
        resp = self.client.post(self.url, self._payload(), format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(Organization.objects.count(), 1)

    def test_first_user_of_new_org_becomes_admin(self):
        """Even if 'Staff' is sent, the first user of a new org becomes Admin."""
        resp = self.client.post(self.url, self._payload(role='Staff'), format='json')
        self.assertEqual(resp.status_code, 201)
        user = User.objects.get(email='admin@acme.com')
        self.assertEqual(user.role, 'Admin')

    def test_subsequent_user_keeps_requested_role(self):
        # Create the org first with an Admin
        self.client.post(self.url, self._payload(), format='json')
        # Add a Staff member to the same org
        resp = self.client.post(self.url, self._payload(
            email='staff@acme.com',
            role='Staff',
        ), format='json')
        self.assertEqual(resp.status_code, 201)
        staff = User.objects.get(email='staff@acme.com')
        self.assertEqual(staff.role, 'Staff')

    def test_duplicate_email_returns_400(self):
        self.client.post(self.url, self._payload(), format='json')
        resp = self.client.post(self.url, self._payload(), format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_password_returns_400(self):
        payload = self._payload()
        del payload['password']
        resp = self.client.post(self.url, payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_response_includes_name_fields(self):
        resp = self.client.post(self.url, self._payload(), format='json')
        data = resp.json()['data']
        self.assertIn('first_name', data)
        self.assertIn('last_name', data)
        self.assertEqual(data['first_name'], 'Alice')


class JWTTokenTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.register_url = '/api/v1/auth/register/'
        self.token_url = '/api/v1/auth/token/'
        self.me_url = '/api/v1/auth/me/'
        # Create a user
        self.client.post(self.register_url, {
            'email': 'user@test.com',
            'password': 'Secret123!',
            'organization_name': 'TestOrg',
            'role': 'Admin',
        }, format='json')

    def _get_token(self):
        resp = self.client.post(self.token_url, {
            'email': 'user@test.com',
            'password': 'Secret123!',
        }, format='json')
        return resp.json()

    def test_login_returns_access_and_refresh_tokens(self):
        data = self._get_token()
        self.assertIn('access', data)
        self.assertIn('refresh', data)

    def test_me_endpoint_requires_auth(self):
        resp = self.client.get(self.me_url)
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_endpoint_returns_profile_with_token(self):
        token = self._get_token()['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(self.me_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.json()['data']['email'], 'user@test.com')

    def test_invalid_credentials_return_401(self):
        resp = self.client.post(self.token_url, {
            'email': 'user@test.com',
            'password': 'WrongPassword',
        }, format='json')
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)
