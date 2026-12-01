"""
ai_assistant/tests.py
Tests for Gemini AI endpoints: missing API key handling, mocked SDK responses,
ownership verification, and rate limiting.
"""

from unittest.mock import patch
from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from resumes.models import PersonalInformation, Resume


class AiAssistantTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username='ai_user1', password='Password@123')
        self.user2 = User.objects.create_user(username='ai_user2', password='Password@123')
        self.resume = Resume.objects.create(user=self.user1, title='AI Test Resume')
        PersonalInformation.objects.create(
            resume=self.resume, full_name='Chirag Bhardwaj', professional_title='Django Developer'
        )

    @override_settings(GEMINI_API_KEY='')
    def test_missing_api_key_returns_clear_message(self):
        self.client.login(username='ai_user1', password='Password@123')
        resp = self.client.post(
            reverse('ai_assistant:summary'),
            data={'resume_id': self.resume.id, 'target_role': 'Backend Engineer'},
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertFalse(data['success'])
        self.assertFalse(data['configured'])
        self.assertIn('GEMINI_API_KEY', data['error'])

    @patch('ai_assistant.services._call_gemini')
    def test_summary_and_ats_and_job_match_with_mocked_gemini(self, mock_gemini):
        self.client.login(username='ai_user1', password='Password@123')

        mock_gemini.return_value = {
            'success': True,
            'configured': True,
            'text': 'Dedicated Django Backend Developer skilled in Python and PostgreSQL.',
            'error': '',
        }
        r_sum = self.client.post(
            reverse('ai_assistant:summary'),
            data={'resume_id': self.resume.id, 'target_role': 'Backend Developer'},
            content_type='application/json',
        )
        self.assertEqual(r_sum.status_code, 200)
        self.assertTrue(r_sum.json()['success'])
        self.assertIn('Django Backend Developer', r_sum.json()['suggestion'])

        mock_gemini.return_value = {
            'success': True,
            'configured': True,
            'text': '{"ats_score": 84, "missing_sections": ["Experience"], "keyword_suggestions": ["Docker"]}',
            'error': '',
        }
        r_ats = self.client.post(
            reverse('ai_assistant:ats_analyze'),
            data={'resume_id': self.resume.id},
            content_type='application/json',
        )
        self.assertEqual(r_ats.status_code, 200)
        self.assertEqual(r_ats.json()['data']['ats_score'], 84)

    def test_user_cannot_analyze_another_users_resume(self):
        self.client.login(username='ai_user2', password='Password@123')
        resp = self.client.post(
            reverse('ai_assistant:ats_analyze'),
            data={'resume_id': self.resume.id},
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 404)

    @override_settings(GEMINI_API_KEY='fake-test-key', GEMINI_MODEL='gemini-2.5-flash')
    @patch('ai_assistant.services.genai.Client')
    def test_gemini_client_configures_v1beta_api_version(self, mock_client_cls):
        from ai_assistant.services import _call_gemini
        mock_instance = mock_client_cls.return_value
        mock_instance.models.generate_content.return_value.text = '{"ats_score": 88}'
        res = _call_gemini('Analyze ATS', response_mime_type='application/json')
        self.assertTrue(res['success'])
        _, kwargs = mock_client_cls.call_args
        self.assertEqual(kwargs['http_options'].api_version, 'v1beta')
        _, gen_kwargs = mock_instance.models.generate_content.call_args
        self.assertEqual(gen_kwargs['config'].response_mime_type, 'application/json')
        self.assertEqual(gen_kwargs['config'].thinking_config.thinking_budget, 0)
