"""
resumes/tests.py
Comprehensive verification of resume CRUD, 10-step wizard formsets, template switching,
A4 PDF generation, user ownership isolation, and Django Admin access.
"""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from resumes.models import (
    Education,
    PersonalInformation,
    Project,
    Resume,
    ResumeTemplate,
    Skill,
)


class ResumeBuilderIntegrationTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(
            username='user_one', email='u1@example.com', password='Password@123'
        )
        self.user2 = User.objects.create_user(
            username='user_two', email='u2@example.com', password='Password@123'
        )
        self.admin_user = User.objects.create_superuser(
            username='super_admin', email='admin@example.com', password='AdminPassword@123'
        )

    def test_landing_and_templates_gallery_render(self):
        self.assertEqual(self.client.get(reverse('resumes:landing')).status_code, 200)
        self.assertEqual(self.client.get(reverse('resumes:templates_gallery')).status_code, 200)
        self.assertEqual(ResumeTemplate.objects.count(), 4)

    def test_multiple_resumes_creation_and_wizard_crud(self):
        self.client.login(username='user_one', password='Password@123')

        # Create Resume 1
        r1 = self.client.post(reverse('resumes:create_resume'), {
            'title': 'Backend Engineer CV',
            'template_name': Resume.TEMPLATE_MODERN,
        })
        res1 = Resume.objects.get(title='Backend Engineer CV')
        self.assertRedirects(r1, reverse('resumes:wizard_step', args=[res1.id, 1]))

        # Create Resume 2
        self.client.post(reverse('resumes:create_resume'), {
            'title': 'Full Stack CV',
            'template_name': Resume.TEMPLATE_DEVELOPER,
        })
        self.assertEqual(Resume.objects.filter(user=self.user1).count(), 2)

        # Step 1: Personal Info
        self.client.post(reverse('resumes:wizard_step', args=[res1.id, 1]), {
            'resume_title': 'Backend Engineer CV Updated',
            'full_name': 'Chirag Bhardwaj',
            'professional_title': 'Senior Django Developer',
            'email': 'chirag@example.com',
            'phone': '+91 9876543210',
            'location': 'New Delhi',
            'next_step': '2',
        })
        res1.refresh_from_db()
        self.assertEqual(res1.title, 'Backend Engineer CV Updated')
        self.assertEqual(res1.personal_info.full_name, 'Chirag Bhardwaj')

        # Step 3: Add & Delete Education via inlineformset
        self.client.post(reverse('resumes:wizard_step', args=[res1.id, 3]), {
            'educations-TOTAL_FORMS': '1',
            'educations-INITIAL_FORMS': '0',
            'educations-MIN_NUM_FORMS': '0',
            'educations-MAX_NUM_FORMS': '1000',
            'educations-0-degree': 'B.Tech CSE',
            'educations-0-institution': 'DTU Delhi',
            'educations-0-start_year': '2022',
            'educations-0-end_year': '2026',
            'educations-0-cgpa': '9.1 CGPA',
            'next_step': '4',
        })
        self.assertEqual(res1.educations.count(), 1)
        edu = res1.educations.first()

        # Delete Education entry
        self.client.post(reverse('resumes:wizard_step', args=[res1.id, 3]), {
            'educations-TOTAL_FORMS': '1',
            'educations-INITIAL_FORMS': '1',
            'educations-MIN_NUM_FORMS': '0',
            'educations-MAX_NUM_FORMS': '1000',
            'educations-0-id': str(edu.id),
            'educations-0-degree': 'B.Tech CSE',
            'educations-0-institution': 'DTU Delhi',
            'educations-0-DELETE': 'on',
            'next_step': '4',
        })
        self.assertEqual(res1.educations.count(), 0)

        # Step 5: Add Project & Delete Project
        self.client.post(reverse('resumes:wizard_step', args=[res1.id, 5]), {
            'projects-TOTAL_FORMS': '1',
            'projects-INITIAL_FORMS': '0',
            'projects-MIN_NUM_FORMS': '0',
            'projects-MAX_NUM_FORMS': '1000',
            'projects-0-name': 'ResumeCraft Platform',
            'projects-0-technologies': 'Django, PostgreSQL',
            'projects-0-description': 'Built scalable AI resume platform.',
            'next_step': '6',
        })
        self.assertEqual(res1.projects.count(), 1)

        # Step 6: Add Skill
        self.client.post(reverse('resumes:wizard_step', args=[res1.id, 6]), {
            'skills-TOTAL_FORMS': '1',
            'skills-INITIAL_FORMS': '0',
            'skills-MIN_NUM_FORMS': '0',
            'skills-MAX_NUM_FORMS': '1000',
            'skills-0-category': Skill.CATEGORY_LANGUAGES,
            'skills-0-name': 'Python',
            'next_step': '7',
        })
        self.assertEqual(res1.skills.count(), 1)

    def test_all_four_templates_render_and_pdf_downloads(self):
        self.client.login(username='user_one', password='Password@123')
        resume = Resume.objects.create(user=self.user1, title='Export Test', template_name='modern')
        PersonalInformation.objects.create(
            resume=resume,
            full_name='Chirag Bhardwaj',
            professional_title='Backend Engineer',
            email='chirag@example.com',
            professional_summary='Experienced Python & Django developer.',
        )
        Education.objects.create(resume=resume, degree='B.Tech CSE', institution='NIT')
        Project.objects.create(resume=resume, name='Cloud App', technologies='Django', description='Built REST API.')
        Skill.objects.create(resume=resume, category=Skill.CATEGORY_LANGUAGES, name='Python')

        for tmpl_slug, _ in Resume.TEMPLATE_CHOICES:
            self.client.post(reverse('resumes:change_template', args=[resume.id]), {'template_name': tmpl_slug})
            resume.refresh_from_db()
            self.assertEqual(resume.template_name, tmpl_slug)

            frame_resp = self.client.get(reverse('resumes:preview_frame', args=[resume.id]))
            self.assertEqual(frame_resp.status_code, 200)
            self.assertEqual(frame_resp.headers.get('X-Frame-Options'), 'SAMEORIGIN')
            self.assertContains(frame_resp, 'Chirag Bhardwaj')
            self.assertContains(frame_resp, 'Cloud App')

            pdf_resp = self.client.get(reverse('resumes:download_pdf', args=[resume.id]))
            self.assertEqual(pdf_resp.status_code, 200)
            self.assertEqual(pdf_resp['Content-Type'], 'application/pdf')
            self.assertIn('Chirag_Bhardwaj_Resume.pdf', pdf_resp['Content-Disposition'])
            self.assertTrue(pdf_resp.content.startswith(b'%PDF'))

    def test_ownership_isolation_prevents_url_manipulation(self):
        resume = Resume.objects.create(user=self.user1, title='Private Resume')
        PersonalInformation.objects.create(resume=resume, full_name='User One')

        self.client.login(username='user_two', password='Password@123')
        self.assertEqual(self.client.get(reverse('resumes:wizard_step', args=[resume.id, 1])).status_code, 404)
        self.assertEqual(self.client.get(reverse('resumes:preview', args=[resume.id])).status_code, 404)
        self.assertEqual(self.client.get(reverse('resumes:download_pdf', args=[resume.id])).status_code, 404)
        self.assertEqual(self.client.post(reverse('resumes:delete_resume', args=[resume.id])).status_code, 404)
        self.assertTrue(Resume.objects.filter(id=resume.id).exists())

    def test_django_admin_panel_accessible(self):
        self.client.login(username='super_admin', password='AdminPassword@123')
        self.assertEqual(self.client.get('/admin/resumes/resume/').status_code, 200)
        self.assertEqual(self.client.get('/admin/resumes/resumetemplate/').status_code, 200)

    def test_live_preview_sync_updates_html_and_autosaves(self):
        self.client.login(username='user_one', password='Password@123')
        resume = Resume.objects.create(user=self.user1, title='Live Sync CV', template_name='modern')
        PersonalInformation.objects.create(resume=resume, full_name='Initial Name')

        # Step 1 live sync saves valid personal info & returns rendered template HTML
        r1 = self.client.post(reverse('resumes:live_preview_sync', args=[resume.id, 1]), {
            'resume_title': 'Live Sync Updated',
            'full_name': 'Chirag Live',
            'professional_title': 'Python Engineer',
            'email': 'live@example.com',
            'phone': '9876543210',
        })
        self.assertEqual(r1.status_code, 200)
        d1 = r1.json()
        self.assertTrue(d1['saved'])
        self.assertIn('Chirag Live', d1['html'])
        self.assertIn('Python Engineer', d1['html'])
        resume.refresh_from_db()
        self.assertEqual(resume.personal_info.full_name, 'Chirag Live')

        # Step 3 live sync renders draft education immediately without duplicating DB rows
        r3 = self.client.post(reverse('resumes:live_preview_sync', args=[resume.id, 3]), {
            'educations-TOTAL_FORMS': '1',
            'educations-INITIAL_FORMS': '0',
            'educations-0-degree': 'B.Tech CSE Live',
            'educations-0-institution': 'Live University',
        })
        self.assertEqual(r3.status_code, 200)
        self.assertIn('B.Tech CSE Live', r3.json()['html'])
        self.assertEqual(resume.educations.count(), 0)

        # Step 9 live sync switches template immediately
        r9 = self.client.post(reverse('resumes:live_preview_sync', args=[resume.id, 9]), {
            'template_name': 'developer',
        })
        self.assertEqual(r9.status_code, 200)
        resume.refresh_from_db()
        self.assertEqual(resume.template_name, 'developer')
        self.assertIn('dev-banner', r9.json()['html'])
        self.assertIn('Python Engineer', r9.json()['html'])
