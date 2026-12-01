"""
resumes/services.py
Services for rendering resume templates dynamically, preparing structured
resume payloads for Gemini AI, and generating A4 PDF downloads.
"""

import io
import os
import re
from collections import OrderedDict
from django.conf import settings
from django.template.loader import render_to_string
from xhtml2pdf import pisa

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


TEMPLATE_FILE_MAP = {
    Resume.TEMPLATE_MODERN: 'resume_templates/modern.html',
    Resume.TEMPLATE_CLASSIC: 'resume_templates/classic.html',
    Resume.TEMPLATE_CREATIVE: 'resume_templates/creative.html',
    Resume.TEMPLATE_DEVELOPER: 'resume_templates/developer.html',
}


def split_lines_to_bullets(text: str):
    """Splits multi-line text into clean bullet strings, stripping leading bullet symbols."""
    if not text:
        return []
    bullets = []
    for raw_line in text.splitlines():
        cleaned = re.sub(r'^[\s•\-\*]+', '', raw_line).strip()
        if cleaned:
            bullets.append(cleaned)
    return bullets


def build_resume_context(resume: Resume, for_pdf: bool = False):
    """
    Collects all normalized relational data for a Resume into a template-ready dict.
    Groups skills by category and structures additional info sections while hiding blank entries.
    """
    personal_info, _ = PersonalInformation.objects.get_or_create(resume=resume)
    educations = list(resume.educations.all())
    experiences = []
    for exp in resume.experiences.all():
        experiences.append({
            'obj': exp,
            'resp_bullets': split_lines_to_bullets(exp.responsibilities),
            'ach_bullets': split_lines_to_bullets(exp.achievements),
        })

    projects = []
    for proj in resume.projects.all():
        projects.append({
            'obj': proj,
            'desc_bullets': split_lines_to_bullets(proj.description),
        })

    skills_by_category = OrderedDict()
    for skill in resume.skills.all():
        skills_by_category.setdefault(skill.category, []).append(skill.name)

    certifications = list(resume.certifications.all())

    additional_by_type = OrderedDict()
    for info in resume.additional_infos.all():
        additional_by_type.setdefault(info.section_type, []).append(info)

    profile_pic_src = None
    if personal_info.profile_picture:
        if for_pdf:
            try:
                pic_path = personal_info.profile_picture.path
                if os.path.exists(pic_path):
                    profile_pic_src = pic_path
            except Exception:
                profile_pic_src = None
        else:
            profile_pic_src = personal_info.profile_picture.url

    return {
        'resume': resume,
        'personal': personal_info,
        'profile_pic_src': profile_pic_src,
        'educations': educations,
        'experiences': experiences,
        'projects': projects,
        'skills_by_category': skills_by_category,
        'all_skills': list(resume.skills.all()),
        'certifications': certifications,
        'additional_by_type': additional_by_type,
        'for_pdf': for_pdf,
    }


def get_template_path(template_name: str) -> str:
    return TEMPLATE_FILE_MAP.get(template_name, 'resume_templates/modern.html')


def build_draft_resume_context(resume: Resume, step: int, post_data) -> dict:
    """
    Builds a live template context merging saved DB rows with unsaved in-progress
    form/formset values from `post_data` for instant real-time preview.
    """
    ctx = build_resume_context(resume, for_pdf=False)

    if step == 1:
        p = ctx['personal']
        draft_personal = PersonalInformation(
            resume=resume,
            full_name=post_data.get('full_name', p.full_name),
            professional_title=post_data.get('professional_title', p.professional_title),
            email=post_data.get('email', p.email),
            phone=post_data.get('phone', p.phone),
            location=post_data.get('location', p.location),
            linkedin=post_data.get('linkedin', p.linkedin),
            github=post_data.get('github', p.github),
            portfolio=post_data.get('portfolio', p.portfolio),
            profile_picture=p.profile_picture,
            professional_summary=p.professional_summary,
            career_objective=p.career_objective,
        )
        ctx['personal'] = draft_personal

    elif step == 2:
        p = ctx['personal']
        p.professional_summary = post_data.get('professional_summary', p.professional_summary)
        p.career_objective = post_data.get('career_objective', p.career_objective)

    elif step in (3, 4, 5, 6, 7, 8):
        prefix_map = {
            3: 'educations',
            4: 'experiences',
            5: 'projects',
            6: 'skills',
            7: 'certifications',
            8: 'additional_infos',
        }
        prefix = prefix_map[step]
        try:
            total = int(post_data.get(f'{prefix}-TOTAL_FORMS', 0))
        except (TypeError, ValueError):
            total = 0

        draft_items = []
        for i in range(total):
            if post_data.get(f'{prefix}-{i}-DELETE') == 'on':
                continue
            if step == 3:
                deg = post_data.get(f'{prefix}-{i}-degree', '').strip()
                inst = post_data.get(f'{prefix}-{i}-institution', '').strip()
                if deg or inst:
                    draft_items.append(Education(
                        degree=deg or 'Degree',
                        institution=inst or 'Institution',
                        location=post_data.get(f'{prefix}-{i}-location', '').strip(),
                        start_year=post_data.get(f'{prefix}-{i}-start_year', '').strip(),
                        end_year=post_data.get(f'{prefix}-{i}-end_year', '').strip(),
                        cgpa=post_data.get(f'{prefix}-{i}-cgpa', '').strip(),
                        description=post_data.get(f'{prefix}-{i}-description', '').strip(),
                    ))
            elif step == 4:
                title = post_data.get(f'{prefix}-{i}-job_title', '').strip()
                company = post_data.get(f'{prefix}-{i}-company', '').strip()
                resp = post_data.get(f'{prefix}-{i}-responsibilities', '').strip()
                ach = post_data.get(f'{prefix}-{i}-achievements', '').strip()
                if title or company or resp:
                    exp_obj = Experience(
                        company=company or 'Company',
                        job_title=title or 'Role',
                        employment_type=post_data.get(f'{prefix}-{i}-employment_type', 'Full-time'),
                        start_date=post_data.get(f'{prefix}-{i}-start_date', '').strip(),
                        end_date=post_data.get(f'{prefix}-{i}-end_date', '').strip(),
                        currently_working=post_data.get(f'{prefix}-{i}-currently_working') == 'on',
                        responsibilities=resp,
                        achievements=ach,
                    )
                    draft_items.append({
                        'obj': exp_obj,
                        'resp_bullets': split_lines_to_bullets(resp),
                        'ach_bullets': split_lines_to_bullets(ach),
                    })
            elif step == 5:
                name = post_data.get(f'{prefix}-{i}-name', '').strip()
                tech = post_data.get(f'{prefix}-{i}-technologies', '').strip()
                desc = post_data.get(f'{prefix}-{i}-description', '').strip()
                if name or tech or desc:
                    proj_obj = Project(
                        name=name or 'Project',
                        technologies=tech,
                        description=desc,
                        github_url=post_data.get(f'{prefix}-{i}-github_url', '').strip(),
                        live_url=post_data.get(f'{prefix}-{i}-live_url', '').strip(),
                    )
                    draft_items.append({
                        'obj': proj_obj,
                        'desc_bullets': split_lines_to_bullets(desc),
                    })
            elif step == 6:
                cat = post_data.get(f'{prefix}-{i}-category', Skill.CATEGORY_LANGUAGES)
                name = post_data.get(f'{prefix}-{i}-name', '').strip()
                if name:
                    draft_items.append((cat, name))
            elif step == 7:
                name = post_data.get(f'{prefix}-{i}-name', '').strip()
                org = post_data.get(f'{prefix}-{i}-organization', '').strip()
                if name or org:
                    draft_items.append(Certification(
                        name=name or 'Certification',
                        organization=org,
                        issue_date=post_data.get(f'{prefix}-{i}-issue_date', '').strip(),
                        credential_url=post_data.get(f'{prefix}-{i}-credential_url', '').strip(),
                    ))
            elif step == 8:
                sec_type = post_data.get(f'{prefix}-{i}-section_type', 'Awards')
                title = post_data.get(f'{prefix}-{i}-title', '').strip()
                desc = post_data.get(f'{prefix}-{i}-description', '').strip()
                if title or desc:
                    draft_items.append(AdditionalInformation(
                        section_type=sec_type,
                        title=title or sec_type,
                        description=desc,
                    ))

        if step == 3:
            ctx['educations'] = draft_items
        elif step == 4:
            ctx['experiences'] = draft_items
        elif step == 5:
            ctx['projects'] = draft_items
        elif step == 6:
            grouped = OrderedDict()
            for cat, name in draft_items:
                grouped.setdefault(cat, []).append(name)
            ctx['skills_by_category'] = grouped
        elif step == 7:
            ctx['certifications'] = draft_items
        elif step == 8:
            grouped = OrderedDict()
            for item in draft_items:
                grouped.setdefault(item.section_type, []).append(item)
            ctx['additional_by_type'] = grouped

    return ctx


def _link_callback(uri, rel):
    """Resolves media/static URIs to local filesystem paths for xhtml2pdf."""
    if uri.startswith(settings.MEDIA_URL):
        path = os.path.join(settings.MEDIA_ROOT, uri.replace(settings.MEDIA_URL, ''))
        if os.path.isfile(path):
            return path
    elif uri.startswith(settings.STATIC_URL):
        rel_path = uri.replace(settings.STATIC_URL, '')
        for static_dir in settings.STATICFILES_DIRS:
            candidate = os.path.join(static_dir, rel_path)
            if os.path.isfile(candidate):
                return candidate
    return uri


def render_resume_pdf(resume: Resume):
    """
    Renders the user's selected resume HTML template and converts it to A4 PDF bytes.
    Returns (pdf_bytes, filename, error_message).
    """
    context = build_resume_context(resume, for_pdf=True)
    template_path = get_template_path(resume.template_name)
    html_string = render_to_string(template_path, context)

    pdf_buffer = io.BytesIO()
    pisa_status = pisa.CreatePDF(
        src=html_string,
        dest=pdf_buffer,
        encoding='utf-8',
        link_callback=_link_callback,
    )

    if pisa_status.err:
        return None, None, "PDF rendering encountered an HTML/CSS formatting error."

    base_name = (
        context['personal'].full_name.strip()
        if context['personal'].full_name.strip()
        else resume.title.strip()
    ) or f"Resume_{resume.id}"
    safe_name = re.sub(r'[^A-Za-z0-9]+', '_', base_name).strip('_')
    filename = f"{safe_name}_Resume.pdf"

    return pdf_buffer.getvalue(), filename, None


def serialize_resume_for_ai(resume: Resume) -> dict:
    """Converts relational resume models into a structured plain dict for AI analysis."""
    ctx = build_resume_context(resume, for_pdf=False)
    p = ctx['personal']
    return {
        'title': resume.title,
        'full_name': p.full_name,
        'professional_title': p.professional_title,
        'email': p.email,
        'phone': p.phone,
        'location': p.location,
        'linkedin': p.linkedin,
        'github': p.github,
        'portfolio': p.portfolio,
        'summary': p.professional_summary,
        'objective': p.career_objective,
        'education': [
            {
                'degree': e.degree,
                'institution': e.institution,
                'years': f"{e.start_year}-{e.end_year}".strip('-'),
                'cgpa': e.cgpa,
            }
            for e in ctx['educations']
        ],
        'experience': [
            {
                'job_title': item['obj'].job_title,
                'company': item['obj'].company,
                'duration': f"{item['obj'].start_date} - {'Present' if item['obj'].currently_working else item['obj'].end_date}".strip(' -'),
                'responsibilities': item['obj'].responsibilities,
                'achievements': item['obj'].achievements,
            }
            for item in ctx['experiences']
        ],
        'projects': [
            {
                'name': item['obj'].name,
                'technologies': item['obj'].technologies,
                'description': item['obj'].description,
            }
            for item in ctx['projects']
        ],
        'skills': {cat: names for cat, names in ctx['skills_by_category'].items()},
        'certifications': [f"{c.name} ({c.organization})" for c in ctx['certifications']],
    }
