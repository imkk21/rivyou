"""
Root URL configuration for Rivyou.

Routes:
    /api/auth/      → users app (registration, login, logout)
    /api/products/  → products app (search, CRUD)
    /api/docs/      → Swagger UI (API documentation)
    /api/schema/    → OpenAPI schema
"""
from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

urlpatterns = [
    path('admin/', admin.site.urls),

    # App routes
    path('api/auth/', include('users.urls')),
    path('api/products/', include('products.urls')),

    # API Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]
