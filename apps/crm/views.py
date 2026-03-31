from rest_framework import viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_headers

from core.mixins import TenantScopedMixin, SoftDeleteMixin, ActivityLogMixin
from core.permissions import IsAdminRole, IsManagerOrAdmin
from core.responses import api_response
from .models import Company, Contact
from .serializers import CompanySerializer, ContactSerializer
from .filters import CompanyFilter, ContactFilter


class CompanyViewSet(
    ActivityLogMixin,
    SoftDeleteMixin,
    TenantScopedMixin,
    viewsets.ModelViewSet,
):
    """
    Full CRUD for Company records scoped to the requesting user's organization.
    - Soft delete (is_deleted=True) instead of hard delete.
    - Activity logged on create, update, and delete.
    - Filtered by industry, country, name; searchable by name and industry.
    """
    serializer_class = CompanySerializer
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_class = CompanyFilter
    search_fields = ['name', 'industry']

    def get_queryset(self):
        # TenantScopedMixin.get_queryset() already scopes to organization
        return super().get_queryset().filter(is_deleted=False)

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        if self.action in ('create', 'update', 'partial_update'):
            return [IsManagerOrAdmin()]
        if self.action == 'destroy':
            return [IsAdminRole()]
        return [IsAuthenticated()]

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['request'] = self.request
        return ctx

    # Override queryset base used by TenantScopedMixin
    queryset = Company.objects.all()

    def perform_create(self, serializer):
        serializer.save(organization=self.request.user.organization)
        instance = serializer.instance
        self._log_activity(self.request, 'CREATE', instance)

    def perform_update(self, serializer):
        serializer.save()
        instance = serializer.instance
        self._log_activity(self.request, 'UPDATE', instance)

    @method_decorator([cache_page(60 * 15), vary_on_headers('Authorization')])
    def list(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return api_response(data=serializer.data, message='Companies retrieved.')

    @method_decorator([cache_page(60 * 15), vary_on_headers('Authorization')])
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return api_response(data=serializer.data, message='Company retrieved.')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return api_response(
            data=self.get_serializer(serializer.instance).data,
            message='Company created.',
            status=201,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return api_response(data=serializer.data, message='Company updated.')


class ContactViewSet(
    ActivityLogMixin,
    SoftDeleteMixin,
    TenantScopedMixin,
    viewsets.ModelViewSet,
):
    """
    Full CRUD for Contact records.
    Works both as a standalone flat route and nested under a Company.
    - Soft delete, tenant isolation, and activity logging enforced.
    """
    serializer_class = ContactSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_class = ContactFilter
    search_fields = ['full_name', 'email']

    queryset = Contact.objects.all()

    def get_queryset(self):
        qs = super().get_queryset().filter(is_deleted=False)
        # Support nested route: /companies/{company_pk}/contacts/
        company_pk = self.kwargs.get('company_pk')
        if company_pk:
            qs = qs.filter(company_id=company_pk)
        return qs

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        if self.action in ('create', 'update', 'partial_update'):
            return [IsManagerOrAdmin()]
        if self.action == 'destroy':
            return [IsAdminRole()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(organization=self.request.user.organization)
        instance = serializer.instance
        self._log_activity(self.request, 'CREATE', instance)

    def perform_update(self, serializer):
        serializer.save()
        instance = serializer.instance
        self._log_activity(self.request, 'UPDATE', instance)

    @method_decorator([cache_page(60 * 15), vary_on_headers('Authorization')])
    def list(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return api_response(data=serializer.data, message='Contacts retrieved.')

    @method_decorator([cache_page(60 * 15), vary_on_headers('Authorization')])
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return api_response(data=serializer.data, message='Contact retrieved.')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return api_response(
            data=self.get_serializer(serializer.instance).data,
            message='Contact created.',
            status=201,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return api_response(data=serializer.data, message='Contact updated.')
