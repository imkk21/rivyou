"""
URL routes for authentication endpoints.

    POST /api/auth/register  → RegisterView
    POST /api/auth/login     → LoginView
    POST /api/auth/logout    → LogoutView
"""
from django.urls import path
from .views import RegisterView, LoginView, LogoutView

urlpatterns = [
    path('register', RegisterView.as_view(), name='auth-register'),
    path('login', LoginView.as_view(), name='auth-login'),
    path('logout', LogoutView.as_view(), name='auth-logout'),
]
