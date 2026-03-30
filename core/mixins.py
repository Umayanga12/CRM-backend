"""
Mixins used across ViewSets.

Includes:
- TenantScopedMixin     : filters querysets to the requesting user's organization
- SoftDeleteMixin       : marks records as is_deleted instead of hard-deleting
- ActivityLogMixin      : writes ActivityLog records on create/update/destroy
"""
from rest_framework.response import Response
from rest_framework import status


class TenantScopedMixin:

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(organization=self.request.user.organization)


class SoftDeleteMixin:


    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.is_deleted = True
        instance.save()

        # Fire activity log for DELETE if ActivityLogMixin is also present
        if hasattr(self, '_log_activity'):
            self._log_activity(request, 'DELETE', instance)

        return Response(
            {'success': True, 'message': 'Record deleted.'},
            status=status.HTTP_200_OK,
        )


class ActivityLogMixin:

    def _log_activity(self, request, action: str, instance):
        """Internal helper – imports deferred to avoid circular imports."""
        from apps.activity.models import ActivityLog  # noqa: PLC0415

        ActivityLog.objects.create(
            organization=request.user.organization,
            user=request.user,
            action=action,
            model_name=instance.__class__.__name__,
            object_id=instance.pk,
        )

    def perform_create(self, serializer):
        instance = serializer.save()
        self._log_activity(self.request, 'CREATE', instance)

    def perform_update(self, serializer):
        instance = serializer.save()
        self._log_activity(self.request, 'UPDATE', instance)

    def perform_destroy(self, instance):
        """
        Called by the default destroy(); overridden here so that if
        SoftDeleteMixin is NOT present the log is still written.
        """
        self._log_activity(self.request, 'DELETE', instance)
        instance.is_deleted = True
        instance.save()
