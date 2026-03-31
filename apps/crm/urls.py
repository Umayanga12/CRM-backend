from django.urls import path, include
from rest_framework_nested import routers
from .views import CompanyViewSet, ContactViewSet

# Flat routes
router = routers.DefaultRouter()
router.register(r'companies', CompanyViewSet, basename='company')
router.register(r'contacts', ContactViewSet, basename='contact-flat')

# Nested route: /companies/{company_pk}/contacts/
companies_router = routers.NestedDefaultRouter(router, r'companies', lookup='company')
companies_router.register(r'contacts', ContactViewSet, basename='company-contact')

urlpatterns = [
    path('', include(router.urls)),
    path('', include(companies_router.urls)),
]
