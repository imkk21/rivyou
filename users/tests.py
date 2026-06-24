from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status

class RegisterTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = '/api/auth/register'

    def test_register_success(self):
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
        User.objects.create_user('existing', 'existing@test.com', 'pass12345')
        data = {
            'username': 'existing',
            'email': 'new@test.com',
            'password': 'securepass123',
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_short_password(self):
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'short',
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_invalid_email(self):
        data = {
            'username': 'testuser',
            'email': 'not-an-email',
            'password': 'securepass123',
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

class LoginTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = '/api/auth/login'
        self.user = User.objects.create_user(
            'loginuser', 'login@test.com', 'securepass123'
        )

    def test_login_success(self):
        data = {'username': 'loginuser', 'password': 'securepass123'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['username'], 'loginuser')

    def test_login_invalid_password(self):
        data = {'username': 'loginuser', 'password': 'wrongpassword'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_nonexistent_user(self):
        data = {'username': 'nobody', 'password': 'securepass123'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

class LogoutTests(TestCase):
    def setUp(self):
        self.client = APIClient()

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
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.access_token}')
        response = self.client.post(
            '/api/auth/logout',
            {'refresh': self.refresh_token},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Logged out successfully.')

    def test_logout_without_auth(self):
        response = self.client.post('/api/auth/logout', format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
