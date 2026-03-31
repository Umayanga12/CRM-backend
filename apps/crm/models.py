import re
from django.core.exceptions import ValidationError
from django.db import models


class Company(models.Model):
    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.CASCADE,
        related_name='companies',
    )
    name = models.CharField(max_length=255)
    industry = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    logo = models.ImageField(upload_to='logos/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        unique_together = [['organization', 'name']]
        ordering = ['name']

    def __str__(self):
        return self.name


class Contact(models.Model):
    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.CASCADE,
        related_name='contacts',
    )
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='contacts',
    )
    full_name = models.CharField(max_length=255)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True, null=True)
    role = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        unique_together = [['company', 'email']]
        ordering = ['full_name']

    def __str__(self):
        return f'{self.full_name} <{self.email}>'

    def clean(self):
        errors = {}

        # 1. Basic email format (ModelField already validates, but explicit here)
        try:
            from django.core.validators import validate_email
            validate_email(self.email)
        except ValidationError:
            errors['email'] = ['Enter a valid email address.']

        # 2. Email uniqueness within the same company (excluding self on update)
        if not errors.get('email'):
            qs = Contact.objects.filter(company=self.company, email=self.email)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                errors['email'] = ['This email is already registered for this company.']

        # 3. Phone validation
        if self.phone:
            pattern = r'^\d{8,15}$'
            if not re.match(pattern, self.phone):
                errors['phone'] = ['Phone must contain 8–15 digits only.']

        if errors:
            raise ValidationError(errors)
