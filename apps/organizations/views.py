from rest_framework import viewsets, mixins
from rest_framework.permissions import IsAuthenticated
from core.permissions import IsAdminRole
from core.responses import api_response
from .models import Organization
from .serializers import OrganizationSerializer


class OrganizationViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """
    Admin-only endpoint to list and view organizations.
    Admins can update organization details (e.g., subscription plan).
    Creation is handled automatically during user registration.
    """
    queryset = Organization.objects.all()

    def get_queryset(self):
        user_org = self.request.user.organization
        if user_org:
            return Organization.objects.filter(id=user_org.id)
        return Organization.objects.none()

    serializer_class = OrganizationSerializer

    def get_permissions(self):
        if self.action in ['update', 'partial_update']:
            return [IsAdminRole()]
        return [IsAuthenticated()]

    def list(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return api_response(data=serializer.data, message='Organizations retrieved.')

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return api_response(data=serializer.data, message='Organization retrieved.')

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return api_response(data=serializer.data, message='Organization updated.')
