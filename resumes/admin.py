"""
resumes/admin.py
Configures comprehensive Django Admin views with inlines, search_fields,
list_display, and list_filter for all Resume models.
"""

from django.contrib import admin
from .models import (
    AdditionalInformation,
    Certification,
    Education,
    Experience,
    PersonalInformation,
    Project,
    Resume,
    ResumeTemplate,
    Skill,
)


class PersonalInformationInline(admin.StackedInline):
    model = PersonalInformation
    extra = 0


class EducationInline(admin.TabularInline):
    model = Education
    extra = 0


class ExperienceInline(admin.TabularInline):
    model = Experience
    extra = 0


class ProjectInline(admin.TabularInline):
    model = Project
    extra = 0


class SkillInline(admin.TabularInline):
    model = Skill
    extra = 0


class CertificationInline(admin.TabularInline):
    model = Certification
    extra = 0


class AdditionalInformationInline(admin.TabularInline):
    model = AdditionalInformation
    extra = 0


@admin.register(ResumeTemplate)
class ResumeTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'badge_label', 'accent_color', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'slug', 'description')


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'user', 'template_name', 'created_at', 'updated_at')
    list_filter = ('template_name', 'created_at', 'updated_at')
    search_fields = ('title', 'user__username', 'user__email', 'personal_info__full_name')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [
        PersonalInformationInline,
        EducationInline,
        ExperienceInline,
        ProjectInline,
        SkillInline,
        CertificationInline,
        AdditionalInformationInline,
    ]


@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ('degree', 'institution', 'resume', 'start_year', 'end_year', 'cgpa')
    list_filter = ('start_year', 'end_year')
    search_fields = ('degree', 'institution', 'resume__title')


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ('job_title', 'company', 'employment_type', 'resume', 'currently_working')
    list_filter = ('employment_type', 'currently_working')
    search_fields = ('job_title', 'company', 'resume__title')


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'technologies', 'resume')
    search_fields = ('name', 'technologies', 'description', 'resume__title')


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'resume')
    list_filter = ('category',)
    search_fields = ('name', 'resume__title')


@admin.register(Certification)
class CertificationAdmin(admin.ModelAdmin):
    list_display = ('name', 'organization', 'issue_date', 'resume')
    search_fields = ('name', 'organization', 'resume__title')


@admin.register(AdditionalInformation)
class AdditionalInformationAdmin(admin.ModelAdmin):
    list_display = ('title', 'section_type', 'resume')
    list_filter = ('section_type',)
    search_fields = ('title', 'description', 'resume__title')
