"""
Tests for user authentication (register, login, logout).
"""
from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status


class RegisterTests(TestCase):
    """Tests for POST /api/auth/register"""

    def setUp(self):
        self.client = APIClient()
        self.url = '/api/auth/register'

    def test_register_success(self):
        """Registration with valid data returns 201 and JWT token."""
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'securepass123',
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', response.data)
        self.assertIn('id', response.data)
        self.assertEqual(response.data['username'], 'testuser')

    def test_register_duplicate_username(self):
        """Duplicate username returns 400."""
        User.objects.create_user('existing', 'existing@test.com', 'pass12345')
        data = {
            'username': 'existing',
            'email': 'new@test.com',
            'password': 'securepass123',
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_short_password(self):
        """Password shorter than 8 chars returns 400."""
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'short',
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_invalid_email(self):
        """Invalid email format returns 400."""
        data = {
            'username': 'testuser',
            'email': 'not-an-email',
            'password': 'securepass123',
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class LoginTests(TestCase):
    """Tests for POST /api/auth/login"""

    def setUp(self):
        self.client = APIClient()
        self.url = '/api/auth/login'
        self.user = User.objects.create_user(
            'loginuser', 'login@test.com', 'securepass123'
        )

    def test_login_success(self):
        """Valid credentials return 200 and JWT token."""
        data = {'username': 'loginuser', 'password': 'securepass123'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['username'], 'loginuser')

    def test_login_invalid_password(self):
        """Wrong password returns 401."""
        data = {'username': 'loginuser', 'password': 'wrongpassword'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_nonexistent_user(self):
        """Non-existent username returns 401."""
        data = {'username': 'nobody', 'password': 'securepass123'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class LogoutTests(TestCase):
    """Tests for POST /api/auth/logout"""

    def setUp(self):
        self.client = APIClient()
        # Register and login to get tokens
        self.user = User.objects.create_user(
            'logoutuser', 'logout@test.com', 'securepass123'
        )
        login_response = self.client.post(
            '/api/auth/login',
            {'username': 'logoutuser', 'password': 'securepass123'},
            format='json',
        )
        self.access_token = login_response.data['token']
        self.refresh_token = login_response.data['refresh']

    def test_logout_success(self):
        """Logout with valid refresh token returns 200."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.access_token}')
        response = self.client.post(
            '/api/auth/logout',
            {'refresh': self.refresh_token},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Logged out successfully.')

    def test_logout_without_auth(self):
        """Logout without JWT returns 401."""
        response = self.client.post('/api/auth/logout', format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
