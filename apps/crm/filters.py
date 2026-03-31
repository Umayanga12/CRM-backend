import django_filters
from .models import Company, Contact


class CompanyFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(field_name='name', lookup_expr='icontains')
    industry = django_filters.CharFilter(field_name='industry', lookup_expr='icontains')
    country = django_filters.CharFilter(field_name='country', lookup_expr='icontains')

    class Meta:
        model = Company
        fields = ['name', 'industry', 'country']


class ContactFilter(django_filters.FilterSet):
    email = django_filters.CharFilter(field_name='email', lookup_expr='icontains')
    role = django_filters.CharFilter(field_name='role', lookup_expr='icontains')
    company = django_filters.NumberFilter(field_name='company__id')

    class Meta:
        model = Contact
        fields = ['email', 'role', 'company']
