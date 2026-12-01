"""
Data migration: Populates the 4 core ResumeTemplate records in the database
so Administrators can view and manage them in Django Admin.
"""

from django.db import migrations


INITIAL_TEMPLATES = [
    {
        'slug': 'modern',
        'name': 'Modern Professional',
        'description': 'Clean single-column ATS-friendly layout with navy blue headings, crisp spacing, and executive hierarchy.',
        'badge_label': 'ATS Favorite',
        'accent_color': '#1E3A8A',
    },
    {
        'slug': 'classic',
        'name': 'Classic Corporate',
        'description': 'Traditional formal black-and-white resume with centered header, serif elegance, and horizontal rules.',
        'badge_label': 'Executive',
        'accent_color': '#111827',
    },
    {
        'slug': 'creative',
        'name': 'Creative Modern',
        'description': 'Two-column layout featuring a sleek navy/purple sidebar for skills and contact details alongside main content.',
        'badge_label': 'Two-Column',
        'accent_color': '#6D28D9',
    },
    {
        'slug': 'developer',
        'name': 'Tech Developer',
        'description': 'Developer-centric layout highlighting GitHub, portfolio links, tech stacks, and engineering projects.',
        'badge_label': 'Tech & SWE',
        'accent_color': '#0F172A',
    },
]


def seed_templates(apps, schema_editor):
    ResumeTemplate = apps.get_model('resumes', 'ResumeTemplate')
    for tmpl in INITIAL_TEMPLATES:
        ResumeTemplate.objects.get_or_create(
            slug=tmpl['slug'],
            defaults={
                'name': tmpl['name'],
                'description': tmpl['description'],
                'badge_label': tmpl['badge_label'],
                'accent_color': tmpl['accent_color'],
                'is_active': True,
            },
        )


def reverse_seed(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('resumes', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_templates, reverse_seed),
    ]
