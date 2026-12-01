"""
accounts/tests.py
Tests for user registration, validation, login (username/email), logout, and profile updates.
"""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class AccountsAuthTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='chirag_dev',
            email='chirag@example.com',
            password='StrongPassword@123',
            first_name='Chirag',
            last_name='Bhardwaj',
        )

    def test_registration_success_and_password_hashing(self):
        resp = self.client.post(reverse('accounts:register'), {
            'full_name': 'Aarav Sharma',
            'email': 'aarav@example.com',
            'username': 'aarav_sharma',
            'password': 'SecurePassword@99',
            'confirm_password': 'SecurePassword@99',
        })
        self.assertRedirects(resp, reverse('resumes:dashboard'))
        created = User.objects.get(username='aarav_sharma')
        self.assertEqual(created.first_name, 'Aarav')
        self.assertNotEqual(created.password, 'SecurePassword@99')
        self.assertTrue(created.check_password('SecurePassword@99'))

    def test_duplicate_username_or_email_rejected(self):
        resp = self.client.post(reverse('accounts:register'), {
            'full_name': 'Dup User',
            'email': 'chirag@example.com',
            'username': 'chirag_dev',
            'password': 'SecurePassword@99',
            'confirm_password': 'SecurePassword@99',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'already exists')
        self.assertContains(resp, 'already taken')

    def test_login_username_and_email_and_logout(self):
        r1 = self.client.post(reverse('accounts:login'), {
            'login_id': 'chirag_dev',
            'password': 'StrongPassword@123',
            'remember_me': 'on',
        })
        self.assertRedirects(r1, reverse('resumes:dashboard'))
        self.assertIn('_auth_user_id', self.client.session)

        logout_resp = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(logout_resp, reverse('resumes:landing'))
        self.assertNotIn('_auth_user_id', self.client.session)

        r2 = self.client.post(reverse('accounts:login'), {
            'login_id': 'chirag@example.com',
            'password': 'StrongPassword@123',
        })
        self.assertRedirects(r2, reverse('resumes:dashboard'))
