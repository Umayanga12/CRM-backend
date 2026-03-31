from rest_framework import serializers
from .models import Company, Contact


class CompanySerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Company
        fields = [
            'id', 'organization', 'name', 'industry', 'country',
            'logo', 'logo_url', 'created_at', 'is_deleted',
        ]
        read_only_fields = ['id', 'organization', 'created_at', 'is_deleted', 'logo_url']
        extra_kwargs = {
            'logo': {'write_only': True, 'required': False},
        }

    def validate_logo(self, value):
        """
        Reject non-image files and files larger than 5 MB.
        Works whether the file comes from local storage or the S3 multipart upload.
        """
        if value:
            # Check content type (set by DRF's ImageField / InMemoryUploadedFile)
            allowed_mime_types = ('image/jpeg', 'image/png', 'image/gif', 'image/webp')
            content_type = getattr(value, 'content_type', '')
            if content_type and content_type not in allowed_mime_types:
                raise serializers.ValidationError(
                    'Unsupported image type. Use JPEG, PNG, GIF, or WEBP.'
                )
            # 5 MB cap — keeps within AWS Free Tier PUT request limits
            max_size = 5 * 1024 * 1024  # 5 MB
            if value.size > max_size:
                raise serializers.ValidationError(
                    'Logo file is too large. Maximum size is 5 MB.'
                )
        return value

    def get_logo_url(self, obj):
        """
        Returns a pre-signed S3 URL if S3 is configured, or a regular URL
        when using local file storage.
        """
        if obj.logo:
            request = self.context.get('request')
            try:
                # S3Boto3Storage generates a pre-signed URL via .url()
                url = obj.logo.url
            except Exception:
                url = None
            if url and request:
                return request.build_absolute_uri(url) if url.startswith('/') else url
            return url
        return None


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = [
            'id', 'organization', 'company', 'full_name', 'email',
            'phone', 'role', 'created_at', 'is_deleted',
        ]
        read_only_fields = ['id', 'organization', 'created_at', 'is_deleted']

    def validate_company(self, value):
        """
        Ensure the chosen company belongs to the requesting user's organization.
        Prevents cross-org data leakage through a crafted company FK.
        """
        request = self.context.get('request')
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            if value.organization != request.user.organization:
                raise serializers.ValidationError(
                    'Company does not belong to your organization.'
                )
        return value

    def validate(self, attrs):
        """
        Cross-field email uniqueness validation (mirrors Contact.clean()).
        """
        company = attrs.get('company') or (self.instance.company if self.instance else None)
        email = attrs.get('email') or (self.instance.email if self.instance else None)

        if company and email:
            qs = Contact.objects.filter(company=company, email=email)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {'email': 'This email is already registered for this company.'}
                )
        return attrs
