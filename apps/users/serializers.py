from rest_framework import serializers
from django.contrib.auth.hashers import make_password
from .models import User
from apps.organizations.serializers import OrganizationSerializer
from apps.organizations.models import Organization 

class UserSerializer(serializers.ModelSerializer):
    organization = OrganizationSerializer(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'email', 'role', 'organization']
        read_only_fields = ['id']


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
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

        organization, _ = Organization.objects.get_or_create(name=org_name)

        user = User.objects.create(
            email=validated_data['email'],
            password=make_password(password),
            role=validated_data.get('role', 'Staff'),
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
