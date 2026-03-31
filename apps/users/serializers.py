from rest_framework import serializers
from django.contrib.auth.hashers import make_password
from .models import User
from apps.organizations.serializers import OrganizationSerializer
from apps.organizations.models import Organization 

class UserSerializer(serializers.ModelSerializer):
    organization = OrganizationSerializer(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'role', 'organization']
        read_only_fields = ['id']


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    role = serializers.ChoiceField(
        choices=[('Admin', 'Admin'), ('Manager', 'Manager'), ('Staff', 'Staff')],
        default='Staff',
    )
    organization_name = serializers.CharField(
        max_length=255,
        help_text='New or existing organization name.',
    )

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return value

    def create(self, validated_data):
        org_name = validated_data.pop('organization_name')
        password = validated_data.pop('password')
        first_name = validated_data.pop('first_name', '')
        last_name = validated_data.pop('last_name', '')

        organization, created = Organization.objects.get_or_create(name=org_name)

        # If it's a new organization, the first user should be an Admin
        role = validated_data.get('role', 'Staff')
        if created:
            role = 'Admin'

        user = User.objects.create(
            email=validated_data['email'],
            password=make_password(password),
            first_name=first_name,
            last_name=last_name,
            role=role,
            organization=organization,
        )
        return user


class LoginSerializer(serializers.Serializer):
    """
    Used only for documentation purposes.
    Actual token issuance is handled by SimpleJWT's TokenObtainPairView.
    """
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class TenantUserSerializer(serializers.ModelSerializer):
    """
    Used for listing users within the same organization.
    """
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'role', 'is_active']
        read_only_fields = ['id', 'email']


class UserCreateSerializer(serializers.ModelSerializer):
    """
    Used by Admins to create new users (Managers/Staff) in their organization.
    """
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ['email', 'password', 'first_name', 'last_name', 'role']

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return value

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User.objects.create(
            **validated_data
        )
        user.set_password(password)
        user.save()
        return user
