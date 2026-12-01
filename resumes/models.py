"""
resumes/models.py
Structured relational database schema for ResumeCraft AI:
- ResumeTemplate (Admin catalog of available templates)
- Resume
- PersonalInformation
- Education
- Experience
- Project
- Skill
- Certification
- AdditionalInformation
"""

from django.contrib.auth.models import User
from django.db import models


class ResumeTemplate(models.Model):
    """Manageable catalog of resume design templates exposed in Django Admin."""
    slug = models.SlugField(max_length=50, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default='')
    badge_label = models.CharField(max_length=60, blank=True, default='ATS-Friendly')
    accent_color = models.CharField(max_length=20, default='#1E3A8A')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']
        verbose_name = 'Resume Template'
        verbose_name_plural = 'Resume Templates'

    def __str__(self):
        return f"{self.name} ({self.slug})"


class Resume(models.Model):
    """Master resume entity owned by an authenticated user."""
    TEMPLATE_MODERN = 'modern'
    TEMPLATE_CLASSIC = 'classic'
    TEMPLATE_CREATIVE = 'creative'
    TEMPLATE_DEVELOPER = 'developer'

    TEMPLATE_CHOICES = [
        (TEMPLATE_MODERN, 'Modern Professional'),
        (TEMPLATE_CLASSIC, 'Classic Corporate'),
        (TEMPLATE_CREATIVE, 'Creative Modern'),
        (TEMPLATE_DEVELOPER, 'Tech Developer'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='resumes'
    )
    title = models.CharField(max_length=200, default='My Professional Resume')
    template_name = models.CharField(
        max_length=30,
        choices=TEMPLATE_CHOICES,
        default=TEMPLATE_MODERN
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'Resume'
        verbose_name_plural = 'Resumes'

    def __str__(self):
        return f"{self.title} ({self.user.username})"

    @property
    def completion_percentage(self):
        """Computes dynamic completion score across populated relational models."""
        score = 0
        pi = getattr(self, 'personal_info', None)
        if pi:
            if pi.full_name:
                score += 15
            if pi.email:
                score += 10
            if pi.professional_title:
                score += 10
            if pi.professional_summary or pi.career_objective:
                score += 15
        if self.educations.exists():
            score += 15
        if self.experiences.exists():
            score += 15
        if self.projects.exists():
            score += 10
        if self.skills.exists():
            score += 10
        return min(100, score)

    @property
    def template_display_name(self):
        return dict(self.TEMPLATE_CHOICES).get(self.template_name, 'Modern Professional')


class PersonalInformation(models.Model):
    """Step 1 & Step 2 fields linked 1-to-1 with a Resume."""
    resume = models.OneToOneField(
        Resume,
        on_delete=models.CASCADE,
        related_name='personal_info'
    )
    full_name = models.CharField(max_length=150, blank=True, default='')
    professional_title = models.CharField(max_length=150, blank=True, default='')
    email = models.EmailField(blank=True, default='')
    phone = models.CharField(max_length=30, blank=True, default='')
    location = models.CharField(max_length=150, blank=True, default='')
    linkedin = models.URLField(blank=True, default='')
    github = models.URLField(blank=True, default='')
    portfolio = models.URLField(blank=True, default='')
    profile_picture = models.ImageField(
        upload_to='profile_pictures/%Y/%m/',
        blank=True,
        null=True
    )
    professional_summary = models.TextField(blank=True, default='')
    career_objective = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = 'Personal Information'
        verbose_name_plural = 'Personal Information'

    def __str__(self):
        return f"Personal Info: {self.full_name or self.resume.title}"


class Education(models.Model):
    """Step 3: Academic degrees and qualifications."""
    resume = models.ForeignKey(
        Resume,
        on_delete=models.CASCADE,
        related_name='educations'
    )
    degree = models.CharField(max_length=150)
    institution = models.CharField(max_length=200)
    location = models.CharField(max_length=120, blank=True, default='')
    start_year = models.CharField(max_length=20, blank=True, default='')
    end_year = models.CharField(max_length=20, blank=True, default='')
    cgpa = models.CharField(max_length=40, blank=True, default='')
    description = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['id']
        verbose_name = 'Education'
        verbose_name_plural = 'Education Entries'

    def __str__(self):
        return f"{self.degree} - {self.institution}"


class Experience(models.Model):
    """Step 4: Work experience and internships."""
    EMPLOYMENT_CHOICES = [
        ('Full-time', 'Full-time'),
        ('Internship', 'Internship'),
        ('Part-time', 'Part-time'),
        ('Contract', 'Contract'),
        ('Freelance', 'Freelance'),
    ]

    resume = models.ForeignKey(
        Resume,
        on_delete=models.CASCADE,
        related_name='experiences'
    )
    company = models.CharField(max_length=150)
    job_title = models.CharField(max_length=150)
    employment_type = models.CharField(
        max_length=30,
        choices=EMPLOYMENT_CHOICES,
        default='Full-time'
    )
    start_date = models.CharField(max_length=40, blank=True, default='')
    end_date = models.CharField(max_length=40, blank=True, default='')
    currently_working = models.BooleanField(default=False)
    responsibilities = models.TextField(blank=True, default='')
    achievements = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['id']
        verbose_name = 'Experience'
        verbose_name_plural = 'Experience Entries'

    def __str__(self):
        return f"{self.job_title} at {self.company}"


class Project(models.Model):
    """Step 5: Academic, personal, and production software projects."""
    resume = models.ForeignKey(
        Resume,
        on_delete=models.CASCADE,
        related_name='projects'
    )
    name = models.CharField(max_length=150)
    technologies = models.CharField(max_length=250, blank=True, default='')
    description = models.TextField(blank=True, default='')
    github_url = models.URLField(blank=True, default='')
    live_url = models.URLField(blank=True, default='')

    class Meta:
        ordering = ['id']
        verbose_name = 'Project'
        verbose_name_plural = 'Projects'

    def __str__(self):
        return self.name


class Skill(models.Model):
    """Step 6: Categorized technical and soft skills."""
    CATEGORY_LANGUAGES = 'Programming Languages'
    CATEGORY_FRAMEWORKS = 'Frameworks'
    CATEGORY_DATABASES = 'Databases'
    CATEGORY_TOOLS = 'Tools'
    CATEGORY_SOFT = 'Soft Skills'
    CATEGORY_OTHER = 'Other Skills'

    CATEGORY_CHOICES = [
        (CATEGORY_LANGUAGES, 'Programming Languages'),
        (CATEGORY_FRAMEWORKS, 'Frameworks'),
        (CATEGORY_DATABASES, 'Databases'),
        (CATEGORY_TOOLS, 'Tools'),
        (CATEGORY_SOFT, 'Soft Skills'),
        (CATEGORY_OTHER, 'Other Skills'),
    ]

    resume = models.ForeignKey(
        Resume,
        on_delete=models.CASCADE,
        related_name='skills'
    )
    category = models.CharField(
        max_length=40,
        choices=CATEGORY_CHOICES,
        default=CATEGORY_LANGUAGES
    )
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ['category', 'id']
        verbose_name = 'Skill'
        verbose_name_plural = 'Skills'

    def __str__(self):
        return f"{self.name} ({self.category})"


class Certification(models.Model):
    """Step 7: Professional certifications and credentials."""
    resume = models.ForeignKey(
        Resume,
        on_delete=models.CASCADE,
        related_name='certifications'
    )
    name = models.CharField(max_length=200)
    organization = models.CharField(max_length=150, blank=True, default='')
    issue_date = models.CharField(max_length=50, blank=True, default='')
    credential_url = models.URLField(blank=True, default='')

    class Meta:
        ordering = ['id']
        verbose_name = 'Certification'
        verbose_name_plural = 'Certifications'

    def __str__(self):
        return self.name


class AdditionalInformation(models.Model):
    """Step 8: Optional Languages, Interests, Volunteer Experience, Awards, Publications."""
    SECTION_CHOICES = [
        ('Languages', 'Languages'),
        ('Interests', 'Interests'),
        ('Volunteer Experience', 'Volunteer Experience'),
        ('Awards', 'Awards'),
        ('Publications', 'Publications'),
    ]

    resume = models.ForeignKey(
        Resume,
        on_delete=models.CASCADE,
        related_name='additional_infos'
    )
    section_type = models.CharField(
        max_length=40,
        choices=SECTION_CHOICES,
        default='Awards'
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['section_type', 'id']
        verbose_name = 'Additional Information'
        verbose_name_plural = 'Additional Information Entries'

    def __str__(self):
        return f"{self.section_type}: {self.title}"
