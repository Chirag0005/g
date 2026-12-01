"""
ai_assistant/services.py
Dedicated Google Gemini AI service module using the official google-genai Python SDK.
Implements all 6 AI writing & diagnostic features while enforcing strict
anti-hallucination rules and graceful handling when GEMINI_API_KEY is unset.
"""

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


def _call_gemini(prompt: str, temperature: float = 0.35, max_tokens: int = 1200) -> dict:
    """
    Executes a request via the official Google GenAI SDK (`google-genai`).
    Returns a standardized dict: {'success': bool, 'text': str, 'configured': bool, 'error': str}.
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
            http_options=types.HttpOptions(api_version='v1beta'),
        )
        config = types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
            system_instruction=ANTI_HALLUCINATION_SYSTEM_INSTRUCTION,
        )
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
        return {
            'success': False,
            'configured': True,
            'text': '',
            'error': f"Gemini AI request failed: {str(exc)}",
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
- Do NOT include headings, multiple variations, introductions like "Here is your summary", or Markdown symbols (**, *, #).
- Base every claim strictly on the provided data.
"""
    res = _call_gemini(prompt, temperature=0.35, max_tokens=450)
    if not res['success']:
        return res

    cleaned = re.sub(r'^(\*\*.*?\*\*|Here is.*?:\s*)', '', res['text'], flags=re.IGNORECASE).strip()
    cleaned = cleaned.replace('**', '').replace('__', '')
    return {'success': True, 'configured': True, 'suggestion': cleaned}


def improve_project_description(project_name: str, technologies: str, raw_description: str) -> dict:
    """Feature 2: Converts basic project notes into 3-4 strong action-oriented bullet points."""
    prompt = f"""
Rewrite the following project description into 3 to 4 concise, ATS-friendly resume bullet points.

Project Name: {project_name}
Technologies Used: {technologies}
User Notes: {raw_description}

Rules:
- Start each bullet with a strong action verb and keep one bullet per line starting with "- ".
- Mention only technologies and functionality stated above (use [X%] placeholder only if suggesting a metric).
- Do NOT include introductory text or markdown bolding (**).
"""
    res = _call_gemini(prompt, temperature=0.3, max_tokens=500)
    if not res['success']:
        return res

    lines = []
    for line in res['text'].splitlines():
        s = re.sub(r'^[\s•\-\*]+', '', line).replace('**', '').strip()
        if s:
            lines.append(s)
    return {'success': True, 'configured': True, 'suggestion': '\n'.join(lines)}


def improve_experience_description(job_title: str, company: str, responsibilities: str, achievements: str = '') -> dict:
    """Feature 3: Converts basic job responsibilities into high-impact XYZ-style bullet points."""
    prompt = f"""
Improve the following work experience responsibilities into 3 to 5 strong resume bullet points.

Job Title: {job_title}
Company: {company}
Responsibilities: {responsibilities}
Achievements: {achievements}

Rules:
- Each line must be a single clear resume bullet starting with an action verb (no intro, no markdown **).
- Strictly preserve facts provided by the user; do not invent numbers or company achievements.
"""
    res = _call_gemini(prompt, temperature=0.3, max_tokens=550)
    if not res['success']:
        return res

    lines = []
    for line in res['text'].splitlines():
        s = re.sub(r'^[\s•\-\*]+', '', line).replace('**', '').strip()
        if s:
            lines.append(s)
    return {'success': True, 'configured': True, 'suggestion': '\n'.join(lines)}


def suggest_skills(target_role: str, existing_skills: list) -> dict:
    """Feature 4: Recommends categorized skills relevant to the target role."""
    prompt = f"""
Based on the target role "{target_role}" and existing skills {json.dumps(existing_skills)},
suggest relevant complementary skills that a candidate targeting this role commonly needs.

Return ONLY valid JSON with this exact structure:
{{
  "Programming Languages": ["skill1", "skill2"],
  "Frameworks": ["skill1", "skill2"],
  "Databases": ["skill1", "skill2"],
  "Tools": ["skill1", "skill2"],
  "Soft Skills": ["skill1", "skill2"]
}}
Do not repeat skills already in {json.dumps(existing_skills)}.
"""
    res = _call_gemini(prompt, temperature=0.35, max_tokens=600)
    if not res['success']:
        return res

    try:
        parsed = _extract_json_block(res['text'])
        return {'success': True, 'configured': True, 'data': parsed}
    except Exception:
        return {'success': True, 'configured': True, 'data': {'Recommended Skills': [res['text']]}}


def analyze_ats_resume(resume_data: dict) -> dict:
    """Feature 5: Evaluates resume completeness, ATS readiness, keyword strength, and improvements."""
    prompt = f"""
Perform an honest, diagnostic ATS compatibility evaluation on this resume JSON:
{json.dumps(resume_data)}

Return ONLY valid JSON with this exact schema:
{{
  "ats_score": 78,
  "missing_sections": ["section1"],
  "weak_descriptions": ["brief observation about weak phrasing"],
  "formatting_suggestions": ["suggestion1"],
  "keyword_suggestions": ["keyword1", "keyword2"],
  "recommendations": ["actionable improvement 1", "actionable improvement 2"]
}}
Score must be an integer 0-100 reflecting actual completeness and clarity. Never invent credentials.
"""
    res = _call_gemini(prompt, temperature=0.25, max_tokens=900)
    if not res['success']:
        return res

    try:
        parsed = _extract_json_block(res['text'])
        return {'success': True, 'configured': True, 'data': parsed}
    except Exception:
        return {
            'success': True,
            'configured': True,
            'data': {
                'ats_score': None,
                'missing_sections': [],
                'weak_descriptions': [],
                'formatting_suggestions': [],
                'keyword_suggestions': [],
                'recommendations': [res['text']],
            },
        }


def match_job_description(resume_data: dict, job_description: str) -> dict:
    """Feature 6: Compares saved resume against a target job posting."""
    prompt = f"""
Compare the candidate's resume against the target job description.

Resume:
{json.dumps(resume_data)}

Job Description:
{job_description}

Return ONLY valid JSON with this exact schema:
{{
  "match_percentage": 75,
  "matching_skills": ["skill1", "skill2"],
  "missing_skills": ["skill3", "skill4"],
  "relevant_keywords": ["kw1", "kw2"],
  "areas_requiring_improvement": ["area1"],
  "tailoring_suggestions": ["suggestion1", "suggestion2"]
}}
Only classify a skill as matching if it genuinely appears in the candidate's resume.
"""
    res = _call_gemini(prompt, temperature=0.25, max_tokens=950)
    if not res['success']:
        return res

    try:
        parsed = _extract_json_block(res['text'])
        return {'success': True, 'configured': True, 'data': parsed}
    except Exception:
        return {
            'success': True,
            'configured': True,
            'data': {
                'match_percentage': None,
                'matching_skills': [],
                'missing_skills': [],
                'relevant_keywords': [],
                'areas_requiring_improvement': [],
                'tailoring_suggestions': [res['text']],
            },
        }
