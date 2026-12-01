"""
ai_assistant/views.py
Authenticated JSON API endpoints for all 6 Google Gemini AI features.
Enforces login, resume ownership, input validation, and rate limiting.
"""

import json
import time
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from resumes.models import Resume
from resumes.services import serialize_resume_for_ai
from . import services as ai_services


def _parse_json(request: HttpRequest) -> dict:
    try:
        return json.loads(request.body.decode('utf-8')) if request.body else {}
    except Exception:
        return {}


def _check_rate_limit(user_id: int) -> bool:
    """Enforces per-user per-minute API request limits to prevent abuse."""
    limit = getattr(settings, 'AI_RATE_LIMIT_PER_MINUTE', 15)
    bucket = int(time.time() // 60)
    key = f"ai_rl_{user_id}_{bucket}"
    current = cache.get(key, 0)
    if current >= limit:
        return False
    cache.set(key, current + 1, timeout=65)
    return True


@login_required
@require_POST
def ai_summary_view(request: HttpRequest):
    if not _check_rate_limit(request.user.id):
        return JsonResponse({'success': False, 'error': 'Rate limit exceeded. Please wait a minute.'}, status=429)

    payload = _parse_json(request)
    resume_id = payload.get('resume_id')
    target_role = str(payload.get('target_role', ''))[:150]

    resume_data = {}
    if resume_id and str(resume_id).isdigit():
        resume = get_object_or_404(Resume, pk=int(resume_id), user=request.user)
        resume_data = serialize_resume_for_ai(resume)
    else:
        resume_data = payload

    result = ai_services.generate_professional_summary(resume_data, target_role)
    return JsonResponse(result)


@login_required
@require_POST
def ai_improve_project_view(request: HttpRequest):
    if not _check_rate_limit(request.user.id):
        return JsonResponse({'success': False, 'error': 'Rate limit exceeded. Please wait a minute.'}, status=429)

    payload = _parse_json(request)
    name = str(payload.get('name', '')).strip()[:200]
    technologies = str(payload.get('technologies', '')).strip()[:300]
    description = str(payload.get('description', '')).strip()[:2000]

    if not description and not name:
        return JsonResponse({'success': False, 'error': 'Please enter a Project Name or Description first.'}, status=400)

    result = ai_services.improve_project_description(name, technologies, description)
    return JsonResponse(result)


@login_required
@require_POST
def ai_improve_experience_view(request: HttpRequest):
    if not _check_rate_limit(request.user.id):
        return JsonResponse({'success': False, 'error': 'Rate limit exceeded. Please wait a minute.'}, status=429)

    payload = _parse_json(request)
    job_title = str(payload.get('job_title', '')).strip()[:150]
    company = str(payload.get('company', '')).strip()[:150]
    responsibilities = str(payload.get('responsibilities', '')).strip()[:2000]
    achievements = str(payload.get('achievements', '')).strip()[:1000]

    if not responsibilities and not job_title:
        return JsonResponse({'success': False, 'error': 'Please enter a Job Title or Responsibilities first.'}, status=400)

    result = ai_services.improve_experience_description(job_title, company, responsibilities, achievements)
    return JsonResponse(result)


@login_required
@require_POST
def ai_suggest_skills_view(request: HttpRequest):
    if not _check_rate_limit(request.user.id):
        return JsonResponse({'success': False, 'error': 'Rate limit exceeded. Please wait a minute.'}, status=429)

    payload = _parse_json(request)
    resume_id = payload.get('resume_id')
    target_role = str(payload.get('target_role', '')).strip()[:150]

    existing_skills = []
    if resume_id and str(resume_id).isdigit():
        resume = get_object_or_404(Resume, pk=int(resume_id), user=request.user)
        existing_skills = list(resume.skills.values_list('name', flat=True))
        if not target_role and hasattr(resume, 'personal_info'):
            target_role = resume.personal_info.professional_title

    if not target_role:
        return JsonResponse({'success': False, 'error': 'Please enter a target job role.'}, status=400)

    result = ai_services.suggest_skills(target_role, existing_skills)
    return JsonResponse(result)


@login_required
@require_POST
def ai_ats_analyze_view(request: HttpRequest):
    if not _check_rate_limit(request.user.id):
        return JsonResponse({'success': False, 'error': 'Rate limit exceeded. Please wait a minute.'}, status=429)

    payload = _parse_json(request)
    resume_id = payload.get('resume_id')
    if not resume_id or not str(resume_id).isdigit():
        return JsonResponse({'success': False, 'error': 'Valid resume_id is required.'}, status=400)

    resume = get_object_or_404(Resume, pk=int(resume_id), user=request.user)
    resume_data = serialize_resume_for_ai(resume)
    result = ai_services.analyze_ats_resume(resume_data)
    return JsonResponse(result)


@login_required
@require_POST
def ai_job_match_view(request: HttpRequest):
    if not _check_rate_limit(request.user.id):
        return JsonResponse({'success': False, 'error': 'Rate limit exceeded. Please wait a minute.'}, status=429)

    payload = _parse_json(request)
    resume_id = payload.get('resume_id')
    job_description = str(payload.get('job_description', '')).strip()[:6000]

    if not resume_id or not str(resume_id).isdigit():
        return JsonResponse({'success': False, 'error': 'Valid resume_id is required.'}, status=400)
    if not job_description:
        return JsonResponse({'success': False, 'error': 'Please paste a target job description.'}, status=400)

    resume = get_object_or_404(Resume, pk=int(resume_id), user=request.user)
    resume_data = serialize_resume_for_ai(resume)
    result = ai_services.match_job_description(resume_data, job_description)
    return JsonResponse(result)
