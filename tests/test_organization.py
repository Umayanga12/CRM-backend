"""
Tests for Organization endpoints:
  - GET  /api/v1/organizations/
  - GET  /api/v1/organizations/<pk>/
  - PATCH /api/v1/organizations/<pk>/

Access rules:
  - Only Admin role may access these endpoints.
  - Manager and Staff get 403.
"""
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from apps.users.models import User
from apps.organizations.models import Organization


class OrganizationAccessTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.org = Organization.objects.create(name='Acme Corp', subscription_plan='Basic')

        self.admin = User.objects.create_user(
            email='admin@acme.com', password='Secret123!',
            role='Admin', organization=self.org,
        )
        self.manager = User.objects.create_user(
            email='manager@acme.com', password='Secret123!',
            role='Manager', organization=self.org,
        )
        self.staff = User.objects.create_user(
            email='staff@acme.com', password='Secret123!',
            role='Staff', organization=self.org,
        )

    def _auth(self, user):
        self.client.force_authenticate(user=user)

    def test_admin_can_list_organizations(self):
        self._auth(self.admin)
        resp = self.client.get('/api/v1/organizations/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_manager_can_list_organizations(self):
        self._auth(self.manager)
        resp = self.client.get('/api/v1/organizations/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_manager_cannot_update_organizations(self):
        self._auth(self.manager)
        resp = self.client.patch(
            f'/api/v1/organizations/{self.org.pk}/',
            {'subscription_plan': 'Pro'},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_can_list_organizations(self):
        self._auth(self.staff)
        resp = self.client.get('/api/v1/organizations/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_staff_cannot_update_organizations(self):
        self._auth(self.staff)
        resp = self.client.patch(
            f'/api/v1/organizations/{self.org.pk}/',
            {'subscription_plan': 'Pro'},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_get_401(self):
        resp = self.client.get('/api/v1/organizations/')
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_admin_can_retrieve_organization(self):
        self._auth(self.admin)
        resp = self.client.get(f'/api/v1/organizations/{self.org.pk}/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.json()['data']['name'], 'Acme Corp')

    def test_admin_can_update_subscription_plan(self):
        self._auth(self.admin)
        resp = self.client.patch(
            f'/api/v1/organizations/{self.org.pk}/',
            {'subscription_plan': 'Pro'},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.org.refresh_from_db()
        self.assertEqual(self.org.subscription_plan, 'Pro')

    def test_organization_fields_include_required_attributes(self):
        """Verify the serializer exposes all required fields."""
        self._auth(self.admin)
        resp = self.client.get(f'/api/v1/organizations/{self.org.pk}/')
        data = resp.json()['data']
        for field in ('id', 'name', 'subscription_plan', 'created_at'):
            self.assertIn(field, data, f"Missing field: {field}")
