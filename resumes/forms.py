"""
resumes/forms.py
Django Forms, ModelForms, and inlineformset_factory definitions
for all 10 steps of the Resume Creation Wizard.
"""

import os
from PIL import Image
from django import forms
from django.core.exceptions import ValidationError
from django.forms import inlineformset_factory

from .models import (
    AdditionalInformation,
    Certification,
    Education,
    Experience,
    PersonalInformation,
    Project,
    Resume,
    Skill,
)


ALLOWED_PHOTO_EXT = {'.jpg', '.jpeg', '.png', '.webp'}
MAX_PHOTO_BYTES = 3 * 1024 * 1024  # 3 MB


class ResumeTitleForm(forms.ModelForm):
    """Used for creating a resume or updating its title/template."""
    class Meta:
        model = Resume
        fields = ['title', 'template_name']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Software Engineer Resume'}),
            'template_name': forms.Select(attrs={'class': 'form-select'}),
        }


class PersonalInfoStepForm(forms.ModelForm):
    """Step 1: Personal Information & Contact Links (with Profile Picture validation)."""
    class Meta:
        model = PersonalInformation
        fields = [
            'full_name', 'professional_title', 'email', 'phone',
            'location', 'linkedin', 'github', 'portfolio', 'profile_picture',
        ]
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Chirag Bhardwaj'}),
            'professional_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Full-Stack Django Developer'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@example.com'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 98765 43210'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'New Delhi, India'}),
            'linkedin': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://linkedin.com/in/username'}),
            'github': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://github.com/username'}),
            'portfolio': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://yourportfolio.com'}),
            'profile_picture': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/png,image/jpeg,image/webp'}),
        }

    def clean_full_name(self):
        name = self.cleaned_data.get('full_name', '').strip()
        if not name:
            raise ValidationError("Full Name is required.")
        return name

    def clean_profile_picture(self):
        photo = self.cleaned_data.get('profile_picture')
        if not photo or not hasattr(photo, 'size'):
            return photo
        ext = os.path.splitext(photo.name)[1].lower()
        if ext not in ALLOWED_PHOTO_EXT:
            raise ValidationError("Profile picture must be JPG, PNG, or WebP.")
        if photo.size > MAX_PHOTO_BYTES:
            raise ValidationError("Profile picture must be under 3 MB.")
        try:
            img = Image.open(photo)
            img.verify()
            photo.seek(0)
        except Exception:
            raise ValidationError("Invalid or corrupted image file.")
        return photo


class SummaryStepForm(forms.ModelForm):
    """Step 2: Professional Summary & Career Objective."""
    class Meta:
        model = PersonalInformation
        fields = ['professional_summary', 'career_objective']
        widgets = {
            'professional_summary': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Concise overview of your technical strengths, achievements, and engineering impact...',
            }),
            'career_objective': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Optional career objective tailored for internships or fresher roles...',
            }),
        }


class EducationForm(forms.ModelForm):
    class Meta:
        model = Education
        fields = ['degree', 'institution', 'location', 'start_year', 'end_year', 'cgpa', 'description']
        widgets = {
            'degree': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'B.Tech in Computer Science'}),
            'institution': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'University / Institute Name'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City, State'}),
            'start_year': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '2022'}),
            'end_year': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '2026 / Present'}),
            'cgpa': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '8.9 CGPA / 88%'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Relevant coursework or honors (optional)'}),
        }


class ExperienceForm(forms.ModelForm):
    class Meta:
        model = Experience
        fields = [
            'company', 'job_title', 'employment_type', 'start_date',
            'end_date', 'currently_working', 'responsibilities', 'achievements',
        ]
        widgets = {
            'company': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Company / Organization'}),
            'job_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Software Engineering Intern'}),
            'employment_type': forms.Select(attrs={'class': 'form-select'}),
            'start_date': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'May 2025'}),
            'end_date': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Aug 2025'}),
            'currently_working': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'responsibilities': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Key responsibilities (one per line)...'}),
            'achievements': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Measurable accomplishments or impact (optional)...'}),
        }


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ['name', 'technologies', 'description', 'github_url', 'live_url']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Project Title'}),
            'technologies': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Python, Django, PostgreSQL, Bootstrap 5'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Describe architecture, features, and outcomes...'}),
            'github_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://github.com/...'}),
            'live_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://demo-url.com'}),
        }


class SkillForm(forms.ModelForm):
    class Meta:
        model = Skill
        fields = ['category', 'name']
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Python, Django, Docker, PostgreSQL'}),
        }


class CertificationForm(forms.ModelForm):
    class Meta:
        model = Certification
        fields = ['name', 'organization', 'issue_date', 'credential_url']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Certification Name'}),
            'organization': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Issuing Organization (e.g. AWS, Coursera)'}),
            'issue_date': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Jan 2026'}),
            'credential_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://credential-link.com'}),
        }


class AdditionalInfoForm(forms.ModelForm):
    class Meta:
        model = AdditionalInformation
        fields = ['section_type', 'title', 'description']
        widgets = {
            'section_type': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Smart India Hackathon Finalist / English, Hindi'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Additional context (optional)'}),
        }


EducationFormSet = inlineformset_factory(
    Resume, Education, form=EducationForm, extra=1, can_delete=True
)
ExperienceFormSet = inlineformset_factory(
    Resume, Experience, form=ExperienceForm, extra=1, can_delete=True
)
ProjectFormSet = inlineformset_factory(
    Resume, Project, form=ProjectForm, extra=1, can_delete=True
)
SkillFormSet = inlineformset_factory(
    Resume, Skill, form=SkillForm, extra=3, can_delete=True
)
CertificationFormSet = inlineformset_factory(
    Resume, Certification, form=CertificationForm, extra=1, can_delete=True
)
AdditionalInfoFormSet = inlineformset_factory(
    Resume, AdditionalInformation, form=AdditionalInfoForm, extra=1, can_delete=True
)
