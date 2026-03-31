from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path('admin/', admin.site.urls),

    # Auth endpoints
    path('api/v1/auth/token/', TokenObtainPairView.as_view(), name='token-obtain-pair'),
    path('api/v1/auth/token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('api/v1/auth/', include('apps.users.urls')),

    # Organizations (admin-only)
    path('api/v1/organizations/', include('apps.organizations.urls')),

    # CRM — companies (flat + nested contacts) and contacts (flat)
    path('api/v1/', include('apps.crm.urls')),

    # Activity logs (read-only)
    path('api/v1/activity-logs/', include('apps.activity.urls')),
]
