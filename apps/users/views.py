from rest_framework import generics, viewsets, mixins
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from core.responses import api_response
from core.permissions import IsAdminRole
from core.mixins import TenantScopedMixin, ActivityLogMixin
from .serializers import RegisterSerializer, UserSerializer, TenantUserSerializer, UserCreateSerializer
from .models import User


class RegisterView(generics.CreateAPIView):
    """
    POST /api/v1/auth/register/
    Creates a user and (if needed) an Organization in a single step.
    No authentication required.
    """
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return api_response(
            data=UserSerializer(user).data,
            message='Registration successful.',
            status=201,
        )


class MeView(generics.RetrieveAPIView):
    """
    GET /api/v1/auth/me/
    Returns the authenticated user's profile.
    """
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

    def retrieve(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_object())
        return api_response(data=serializer.data, message='User profile retrieved.')


class UserViewSet(
    TenantScopedMixin,
    ActivityLogMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """
    /api/v1/auth/users/
    Admin-only endpoint to manage users within the organization.
    """
    queryset = User.objects.all()

    def get_permissions(self):
        return [IsAdminRole()]

    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        return TenantUserSerializer

    def perform_create(self, serializer):
        instance = serializer.save(organization=self.request.user.organization)
        self._log_activity(self.request, 'CREATE', instance)

    def perform_destroy(self, instance):
        # Prevent self-deletion
        if instance == self.request.user:
            from rest_framework.exceptions import ValidationError
            raise ValidationError("You cannot delete your own account.")
        self._log_activity(self.request, 'DELETE', instance)
        instance.delete()

    def list(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return api_response(data=serializer.data, message='Users retrieved.')

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return api_response(data=serializer.data, message='User retrieved.')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        
        # Return the created user using the read serializer structure
        response_serializer = TenantUserSerializer(serializer.instance)
        return api_response(
            data=response_serializer.data,
            message='User created successfully.',
            status=201,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()
        self._log_activity(request, 'UPDATE', instance)
        return api_response(data=serializer.data, message='User updated successfully.')

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(
            {'success': True, 'message': 'User deleted successfully.'},
            status=200,
        )
