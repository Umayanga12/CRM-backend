from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated

from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_headers

from core.mixins import TenantScopedMixin
from core.responses import api_response
from .models import ActivityLog
from .serializers import ActivityLogSerializer


class ActivityLogViewSet(
    TenantScopedMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """
    Read-only endpoint for activity logs scoped to the requesting user's organization.
    No create, update, or delete allowed via the API — logs are written automatically.
    """
    serializer_class = ActivityLogSerializer
    queryset = ActivityLog.objects.all()
    permission_classes = [IsAuthenticated]

    @method_decorator([cache_page(60 * 15), vary_on_headers('Authorization')])
    def list(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return api_response(data=serializer.data, message='Activity logs retrieved.')

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return api_response(data=serializer.data, message='Activity log retrieved.')
