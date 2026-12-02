"""
ai_assistant/services.py
Dedicated Google Gemini AI service module using the official google-genai Python SDK.
Implements all 6 AI writing & diagnostic features while enforcing strict
anti-hallucination rules and graceful handling when GEMINI_API_KEY is unset.
"""

import importlib
import json
import logging
import re
from django.conf import settings
from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

ANTI_HALLUCINATION_SYSTEM_INSTRUCTION = (
    "You are an expert technical resume editor and career coach. "
    "STRICT RULE: Never fabricate, invent, or exaggerate companies, job titles, degrees, "
    "certifications, skills, projects, or numerical metrics that the user did not provide. "
    "Only refine, organize, and articulate facts present in the user's input. "
    "If metrics are helpful but missing, suggest a bracketed placeholder like [X%] or [N users] "
    "rather than inventing numbers."
)


def _strip_markdown(text: str) -> str:
    """Removes raw Markdown formatting characters (**, __, `, #) for clean resume text."""
    cleaned = text.replace('**', '').replace('__', '').replace('`', '')
    cleaned = re.sub(r'^\s*#{1,6}\s*', '', cleaned, flags=re.MULTILINE)
    return cleaned.strip()


def _extract_json_block(raw_text: str):
    """Extracts and parses a JSON object from Gemini output cleanly."""
    cleaned = raw_text.strip()
    fence_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_match = re.search(r'\{.*\}', cleaned, re.DOTALL)
        if brace_match:
            cleaned = brace_match.group(0)
    return json.loads(cleaned)


def _build_http_options() -> types.HttpOptions:
    """Builds v1beta HttpOptions and prefers IPv4 transport to avoid unmapped IPv6 cloud ranges."""
    options_kwargs = {'api_version': 'v1beta'}
    for mod_name in ('httpx', 'httpx2'):
        try:
            http_mod = importlib.import_module(mod_name)
            options_kwargs['client_args'] = {
                'transport': http_mod.HTTPTransport(local_address='0.0.0.0'),
            }
            break
        except Exception:
            continue
    return types.HttpOptions(**options_kwargs)


def _call_gemini(
    prompt: str,
    temperature: float = 0.35,
    max_tokens: int = 2048,
    response_mime_type: str = None,
) -> dict:
    """
    Executes a request via the official Google GenAI SDK (`google-genai`).
    Uses v1beta for system_instruction compatibility and disables Gemini 2.5
    thinking tokens so output JSON/bullets are never truncated.
    """
    api_key = getattr(settings, 'GEMINI_API_KEY', '') or ''
    if not api_key or api_key == 'your_gemini_api_key_here':
        return {
            'success': False,
            'configured': False,
            'text': '',
            'error': (
                'GEMINI_API_KEY is not configured. Add your Google Gemini API key to the .env file '
                'or environment variables to enable AI suggestions.'
            ),
        }

    model_name = getattr(settings, 'GEMINI_MODEL', 'gemini-2.5-flash') or 'gemini-2.5-flash'

    try:
        client = genai.Client(
            api_key=api_key,
            http_options=_build_http_options(),
        )
        config_kwargs = {
            'temperature': temperature,
            'max_output_tokens': max_tokens,
            'system_instruction': ANTI_HALLUCINATION_SYSTEM_INSTRUCTION,
        }
        if response_mime_type:
            config_kwargs['response_mime_type'] = response_mime_type
        if '2.5' in model_name.lower():
            config_kwargs['thinking_config'] = types.ThinkingConfig(thinking_budget=0)

        config = types.GenerateContentConfig(**config_kwargs)
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=config,
        )
        text = (response.text or '').strip()
        if not text:
            return {
                'success': False,
                'configured': True,
                'text': '',
                'error': 'Gemini returned an empty response. Please try again.',
            }
        return {'success': True, 'configured': True, 'text': text, 'error': ''}
    except Exception as exc:
        logger.error("Gemini API error: %s", exc, exc_info=True)
        err_str = str(exc)
        if 'User location is not supported' in err_str or 'FAILED_PRECONDITION' in err_str:
            friendly = (
                "Google Gemini API rejected this request because the hosting server's region/IP "
                "is not supported for Gemini Developer API access. To fix this in production, "
                "deploy your Render Web Service in a supported US region (such as Oregon / US West "
                "or Ohio / US East) using the same Neon DATABASE_URL and GEMINI_API_KEY."
            )
        elif 'RESOURCE_EXHAUSTED' in err_str or '429' in err_str:
            friendly = (
                "Gemini API free-tier quota limit reached temporarily. Please wait a minute and try again."
            )
        else:
            friendly = f"Gemini AI request failed: {err_str}"
        return {
            'success': False,
            'configured': True,
            'text': '',
            'error': friendly,
        }


def generate_professional_summary(resume_data: dict, target_role: str = '') -> dict:
    """Feature 1: Generates a clean, ready-to-use 3-4 sentence professional summary."""
    role = target_role or resume_data.get('professional_title') or 'Software Engineer'
    prompt = f"""
Write ONE concise, impactful professional resume summary (3 to 4 sentences) for the candidate below.

Candidate Details:
- Name: {resume_data.get('full_name') or 'Candidate'}
- Target Role: {role}
- Education: {json.dumps(resume_data.get('education', []))}
- Skills: {json.dumps(resume_data.get('skills', {}))}
- Experience: {json.dumps(resume_data.get('experience', []))}
- Projects: {json.dumps(resume_data.get('projects', []))}

Strict formatting rules:
- Output ONLY the final summary paragraph.
- Do NOT include headings, multiple variations, introductions like "Here is your summary", or Markdown symbols (**, *, `, #).
- Base every claim strictly on the provided data.
"""
    res = _call_gemini(prompt, temperature=0.35, max_tokens=1024)
    if not res['success']:
        return res

    cleaned = re.sub(r'^(\*\*.*?\*\*|Here is.*?:\s*)', '', res['text'], flags=re.IGNORECASE).strip()
    cleaned = _strip_markdown(cleaned)
    return {'success': True, 'configured': True, 'suggestion': cleaned}


def improve_project_description(project_name: str, technologies: str, raw_description: str) -> dict:
    """Feature 2: Converts project details into 3-4 strong action-oriented bullet points."""
    prompt = f"""
Write 3 to 4 concise, ATS-friendly resume bullet points for the following project.

Project Name: {project_name or 'Software Project'}
Technologies Used: {technologies or 'Not specified'}
User Notes: {raw_description or 'Draft professional bullet points describing this project without inventing fake metrics.'}

Rules:
- Start each bullet with a strong action verb and keep one bullet per line starting with "- ".
- Mention only technologies and functionality stated above (use [X%] placeholder only if suggesting a metric).
- Do NOT include introductory text or any Markdown formatting (**, __, `, #).
"""
    res = _call_gemini(prompt, temperature=0.3, max_tokens=1024)
    if not res['success']:
        return res

    lines = []
    for line in res['text'].splitlines():
        s = _strip_markdown(re.sub(r'^[\s•\-\*]+', '', line))
        if s:
            lines.append(s)
    return {'success': True, 'configured': True, 'suggestion': '\n'.join(lines)}


def improve_experience_description(job_title: str, company: str, responsibilities: str, achievements: str = '') -> dict:
    """Feature 3: Converts work responsibilities into high-impact resume bullet points."""
    prompt = f"""
Write 3 to 5 strong, professional resume bullet points for the following role.

Job Title: {job_title or 'Team Member'}
Company: {company or 'Organization'}
Responsibilities: {responsibilities or 'Draft clear, realistic responsibility bullets for this role without inventing fake metrics.'}
Achievements: {achievements}

Rules:
- Each line must be a single clear resume bullet starting with an action verb (no intro, no **, __, or backticks `).
- Strictly preserve facts provided by the user; do not invent numbers or company achievements.
"""
    res = _call_gemini(prompt, temperature=0.3, max_tokens=1024)
    if not res['success']:
        return res

    lines = []
    for line in res['text'].splitlines():
        s = _strip_markdown(re.sub(r'^[\s•\-\*]+', '', line))
        if s:
            lines.append(s)
    return {'success': True, 'configured': True, 'suggestion': '\n'.join(lines)}


def suggest_skills(target_role: str, existing_skills: list) -> dict:
    """Feature 4: Recommends categorized skills relevant to the target role as strict JSON."""
    prompt = f"""
Based on the target role "{target_role}" and existing skills {json.dumps(existing_skills)},
suggest 3 to 5 relevant skills per category that a candidate targeting this role needs.

Return strictly a JSON object with these keys:
{{
  "Programming Languages": ["skill1", "skill2"],
  "Frameworks": ["skill1", "skill2"],
  "Databases": ["skill1", "skill2"],
  "Tools": ["skill1", "skill2"],
  "Soft Skills": ["skill1", "skill2"]
}}
Do not repeat skills already in {json.dumps(existing_skills)}.
"""
    res = _call_gemini(
        prompt,
        temperature=0.35,
        max_tokens=1500,
        response_mime_type='application/json',
    )
    if not res['success']:
        return res

    try:
        parsed = _extract_json_block(res['text'])
        return {'success': True, 'configured': True, 'data': parsed}
    except Exception:
        return {
            'success': False,
            'configured': True,
            'error': 'Could not parse skill suggestions JSON. Please try again.',
        }


def analyze_ats_resume(resume_data: dict) -> dict:
    """Feature 5: Evaluates resume completeness, ATS readiness, keyword strength, and improvements."""
    prompt = f"""
Perform an honest, diagnostic ATS compatibility evaluation on this resume JSON:
{json.dumps(resume_data)}

Return strictly a JSON object with this exact schema:
{{
  "ats_score": 78,
  "missing_sections": ["section1"],
  "weak_descriptions": ["brief observation about weak phrasing"],
  "formatting_suggestions": ["suggestion1"],
  "keyword_suggestions": ["keyword1", "keyword2"],
  "recommendations": ["actionable improvement 1", "actionable improvement 2"]
}}
Rules:
- ats_score must be an integer 0-100 reflecting actual resume completeness, clarity, and quantified detail.
- Keep each list concise (2 to 5 actionable items).
- Never invent credentials or fake experience.
"""
    res = _call_gemini(
        prompt,
        temperature=0.25,
        max_tokens=2048,
        response_mime_type='application/json',
    )
    if not res['success']:
        return res

    try:
        parsed = _extract_json_block(res['text'])
        return {'success': True, 'configured': True, 'data': parsed}
    except Exception:
        return {
            'success': False,
            'configured': True,
            'error': 'ATS analyzer received an incomplete response. Please click Analyze ATS Score again.',
        }


def match_job_description(resume_data: dict, job_description: str) -> dict:
    """Feature 6: Compares saved resume against a target job posting or role."""
    prompt = f"""
Compare the candidate's resume against the target job description or target role.

Resume:
{json.dumps(resume_data)}

Target Job Description / Role:
{job_description}

Return strictly a JSON object with this exact schema:
{{
  "match_percentage": 75,
  "matching_skills": ["skill1", "skill2"],
  "missing_skills": ["skill3", "skill4"],
  "relevant_keywords": ["kw1", "kw2"],
  "areas_requiring_improvement": ["area1"],
  "tailoring_suggestions": ["suggestion1", "suggestion2"]
}}
Rules:
- Only classify a skill as matching if it genuinely appears in the candidate's resume.
- If the user provided a short role title (e.g. "front end developer"), evaluate against standard industry requirements for that role.
- Keep each list concise (2 to 6 clear items).
"""
    res = _call_gemini(
        prompt,
        temperature=0.25,
        max_tokens=2048,
        response_mime_type='application/json',
    )
    if not res['success']:
        return res

    try:
        parsed = _extract_json_block(res['text'])
        return {'success': True, 'configured': True, 'data': parsed}
    except Exception:
        return {
            'success': False,
            'configured': True,
            'error': 'Job matcher received an incomplete response. Please try again.',
        }
