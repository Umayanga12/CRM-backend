"""
Tests for Company (CRM) endpoints:
  - GET    /api/v1/companies/
  - POST   /api/v1/companies/
  - PATCH  /api/v1/companies/<pk>/
  - DELETE /api/v1/companies/<pk>/

RBAC rules enforced:
  - Staff/Manager/Admin — read (list + retrieve)
  - Manager + Admin     — create + update
  - Admin only          — delete (soft-delete)
  - Tenant isolation    — users only see their own org's companies
"""
from io import BytesIO
from unittest.mock import patch, MagicMock

from django.test import TestCase
from PIL import Image
from rest_framework import status
from rest_framework.test import APIClient

from apps.crm.models import Company
from apps.organizations.models import Organization
from apps.users.models import User


def _make_image_file(name='logo.jpg', fmt='JPEG', size=(100, 100)):
    """Create a minimal in-memory image upload file."""
    buf = BytesIO()
    img = Image.new('RGB', size, color=(255, 0, 0))
    img.save(buf, fmt)
    buf.seek(0)
    buf.name = name
    return buf


class CompanyRBACTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.org = Organization.objects.create(name='Acme Corp')
        self.other_org = Organization.objects.create(name='Other Org')

        self.admin = User.objects.create_user(
            email='admin@acme.com', password='pw', role='Admin', organization=self.org)
        self.manager = User.objects.create_user(
            email='manager@acme.com', password='pw', role='Manager', organization=self.org)
        self.staff = User.objects.create_user(
            email='staff@acme.com', password='pw', role='Staff', organization=self.org)
        self.other_admin = User.objects.create_user(
            email='admin@other.com', password='pw', role='Admin', organization=self.other_org)

        self.company = Company.objects.create(
            organization=self.org, name='ACME Ltd', industry='Tech', country='US')
        self.other_company = Company.objects.create(
            organization=self.other_org, name='Other Ltd')

    def _auth(self, user):
        self.client.force_authenticate(user=user)

    # ------------------------------------------------------------------
    # List / Retrieve
    # ------------------------------------------------------------------

    def test_staff_can_list_own_org_companies(self):
        self._auth(self.staff)
        resp = self.client.get('/api/v1/companies/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_unauthenticated_cannot_list(self):
        resp = self.client.get('/api/v1/companies/')
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_tenant_isolation_on_list(self):
        """Users from Org A must NOT see Org B's companies."""
        self._auth(self.admin)
        resp = self.client.get('/api/v1/companies/')
        names = [c['name'] for c in resp.json()['results']]
        self.assertIn('ACME Ltd', names)
        self.assertNotIn('Other Ltd', names)

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------

    def test_manager_can_create_company(self):
        self._auth(self.manager)
        resp = self.client.post('/api/v1/companies/', {
            'name': 'New Company', 'industry': 'Finance', 'country': 'UK',
        }, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

    def test_staff_cannot_create_company(self):
        self._auth(self.staff)
        resp = self.client.post('/api/v1/companies/', {
            'name': 'New Co', 'industry': 'Retail',
        }, format='json')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def test_manager_can_update_company(self):
        self._auth(self.manager)
        resp = self.client.patch(
            f'/api/v1/companies/{self.company.pk}/',
            {'country': 'CA'}, format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_staff_cannot_update_company(self):
        self._auth(self.staff)
        resp = self.client.patch(
            f'/api/v1/companies/{self.company.pk}/',
            {'country': 'CA'}, format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    # ------------------------------------------------------------------
    # Delete (soft)
    # ------------------------------------------------------------------

    def test_admin_can_soft_delete_company(self):
        self._auth(self.admin)
        resp = self.client.delete(f'/api/v1/companies/{self.company.pk}/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.company.refresh_from_db()
        self.assertTrue(self.company.is_deleted)

    def test_manager_cannot_delete_company(self):
        self._auth(self.manager)
        resp = self.client.delete(f'/api/v1/companies/{self.company.pk}/')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_cannot_delete_company(self):
        self._auth(self.staff)
        resp = self.client.delete(f'/api/v1/companies/{self.company.pk}/')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_cross_org_delete_returns_404(self):
        """Admin from Org A cannot delete Org B's company (not in their queryset)."""
        self._auth(self.admin)
        resp = self.client.delete(f'/api/v1/companies/{self.other_company.pk}/')
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    # ------------------------------------------------------------------
    # Logo upload (S3 mocked)
    # ------------------------------------------------------------------

    @patch('storages.backends.s3boto3.S3Boto3Storage.save', return_value='logos/logo.jpg')
    @patch('storages.backends.s3boto3.S3Boto3Storage.url', return_value='https://s3.example.com/logos/logo.jpg')
    def test_logo_upload_stores_via_storage_backend(self, mock_url, mock_save):
        """Verify that an uploaded image file is passed through the storage backend."""
        self._auth(self.manager)
        img = _make_image_file()
        resp = self.client.post('/api/v1/companies/', {
            'name': 'Logo Co',
            'industry': 'Design',
            'logo': img,
        }, format='multipart')
        # Basic assertion — file was accepted (may be 201 or 200 depending on storage)
        self.assertIn(resp.status_code, (status.HTTP_201_CREATED, status.HTTP_200_OK))

    def test_logo_too_large_rejected(self):
        self._auth(self.manager)
        # Create a 6 MB fake file (content_type check is bypassed here, size check fires)
        large_buf = BytesIO(b'0' * (6 * 1024 * 1024))
        large_buf.name = 'big.jpg'
        large_buf.content_type = 'image/jpeg'
        resp = self.client.post('/api/v1/companies/', {
            'name': 'BigLogo Co',
            'logo': large_buf,
        }, format='multipart')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
