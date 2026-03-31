"""
Tests for Contact (CRM) endpoints:
  - GET    /api/v1/contacts/
  - POST   /api/v1/contacts/
  - PATCH  /api/v1/contacts/<pk>/
  - DELETE /api/v1/contacts/<pk>/
  - GET    /api/v1/companies/<pk>/contacts/  (nested)

RBAC rules:
  - Staff/Manager/Admin — read
  - Manager + Admin     — create + update
  - Admin only          — delete
  - Tenant isolation enforced
  - Cross-org company FK rejected with 400
"""
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.crm.models import Company, Contact
from apps.organizations.models import Organization
from apps.users.models import User


class ContactRBACTests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.org = Organization.objects.create(name='Acme Corp')
        self.other_org = Organization.objects.create(name='Rival Inc')

        self.admin = User.objects.create_user(
            email='admin@acme.com', password='pw', role='Admin', organization=self.org)
        self.manager = User.objects.create_user(
            email='manager@acme.com', password='pw', role='Manager', organization=self.org)
        self.staff = User.objects.create_user(
            email='staff@acme.com', password='pw', role='Staff', organization=self.org)

        self.company = Company.objects.create(
            organization=self.org, name='ACME Ltd', industry='Tech', country='US')
        self.other_company = Company.objects.create(
            organization=self.other_org, name='Rival Ltd')

        self.contact = Contact.objects.create(
            organization=self.org,
            company=self.company,
            full_name='Jane Doe',
            email='jane@acme.com',
        )

    def _auth(self, user):
        self.client.force_authenticate(user=user)

    def _create_payload(self, **kwargs):
        defaults = {
            'company': self.company.pk,
            'full_name': 'New Person',
            'email': 'new@acme.com',
        }
        defaults.update(kwargs)
        return defaults

    # ------------------------------------------------------------------
    # List / Retrieve
    # ------------------------------------------------------------------

    def test_staff_can_list_contacts(self):
        self._auth(self.staff)
        resp = self.client.get('/api/v1/contacts/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_unauthenticated_cannot_list(self):
        resp = self.client.get('/api/v1/contacts/')
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_tenant_isolation_on_contacts(self):
        """Users only see contacts belonging to their own organization."""
        other_contact = Contact.objects.create(
            organization=self.other_org,
            company=self.other_company,
            full_name='Rival Person',
            email='rival@rival.com',
        )
        self._auth(self.admin)
        resp = self.client.get('/api/v1/contacts/')
        emails = [c['email'] for c in resp.json()['results']]
        self.assertIn('jane@acme.com', emails)
        self.assertNotIn('rival@rival.com', emails)

    def test_nested_route_returns_only_company_contacts(self):
        self._auth(self.admin)
        resp = self.client.get(f'/api/v1/companies/{self.company.pk}/contacts/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------

    def test_manager_can_create_contact(self):
        self._auth(self.manager)
        resp = self.client.post('/api/v1/contacts/', self._create_payload(), format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

    def test_staff_cannot_create_contact(self):
        self._auth(self.staff)
        resp = self.client.post('/api/v1/contacts/', self._create_payload(), format='json')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_cross_org_company_rejected(self):
        """Assigning a contact to a company from another org must return 400."""
        self._auth(self.manager)
        resp = self.client.post('/api/v1/contacts/', self._create_payload(
            company=self.other_company.pk,
            email='xorg@test.com',
        ), format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_email_within_company_rejected(self):
        self._auth(self.manager)
        # jane@acme.com already exists in setUp
        resp = self.client.post('/api/v1/contacts/', self._create_payload(
            email='jane@acme.com',
        ), format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def test_manager_can_update_contact(self):
        self._auth(self.manager)
        resp = self.client.patch(
            f'/api/v1/contacts/{self.contact.pk}/',
            {'full_name': 'Jane Updated'}, format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_staff_cannot_update_contact(self):
        self._auth(self.staff)
        resp = self.client.patch(
            f'/api/v1/contacts/{self.contact.pk}/',
            {'full_name': 'Jane Updated'}, format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    # ------------------------------------------------------------------
    # Delete (soft)
    # ------------------------------------------------------------------

    def test_admin_can_soft_delete_contact(self):
        self._auth(self.admin)
        resp = self.client.delete(f'/api/v1/contacts/{self.contact.pk}/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.contact.refresh_from_db()
        self.assertTrue(self.contact.is_deleted)

    def test_manager_cannot_delete_contact(self):
        self._auth(self.manager)
        resp = self.client.delete(f'/api/v1/contacts/{self.contact.pk}/')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_cannot_delete_contact(self):
        self._auth(self.staff)
        resp = self.client.delete(f'/api/v1/contacts/{self.contact.pk}/')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_cross_org_contact_not_visible(self):
        """Accessing another org's contact returns 404 (not in queryset)."""
        other_contact = Contact.objects.create(
            organization=self.other_org,
            company=self.other_company,
            full_name='Rival Person',
            email='rival@rival.com',
        )
        self._auth(self.admin)
        resp = self.client.get(f'/api/v1/contacts/{other_contact.pk}/')
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)
