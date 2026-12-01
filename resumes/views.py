"""
resumes/views.py
Handles landing page, template gallery, user dashboard, 10-step resume wizard,
live preview, template switching, PDF download, and strict ownership enforcement.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.views.decorators.cache import never_cache
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST

from .forms import (
    AdditionalInfoFormSet,
    CertificationFormSet,
    EducationFormSet,
    ExperienceFormSet,
    PersonalInfoStepForm,
    ProjectFormSet,
    ResumeTitleForm,
    SkillFormSet,
    SummaryStepForm,
)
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
from .services import build_draft_resume_context, build_resume_context, get_template_path, render_resume_pdf


WIZARD_STEPS = [
    (1, 'Personal Info'),
    (2, 'Summary'),
    (3, 'Education'),
    (4, 'Experience'),
    (5, 'Projects'),
    (6, 'Skills'),
    (7, 'Certifications'),
    (8, 'Additional'),
    (9, 'Template'),
    (10, 'Final Preview'),
]


def landing_page(request: HttpRequest):
    """Public SaaS landing page with template gallery and feature overview."""
    templates_catalog = ResumeTemplate.objects.filter(is_active=True)
    return render(request, 'landing.html', {
        'page_title': 'ResumeCraft AI – Build a Resume That Gets You Noticed',
        'templates_catalog': templates_catalog,
    })


def templates_gallery(request: HttpRequest):
    """Public page showcasing all four resume templates."""
    templates_catalog = ResumeTemplate.objects.filter(is_active=True)
    return render(request, 'resumes/templates_gallery.html', {
        'page_title': 'Resume Templates – ResumeCraft AI',
        'templates_catalog': templates_catalog,
    })


@login_required
def dashboard_view(request: HttpRequest):
    """Authenticated User Dashboard showing saved resumes and summary metrics."""
    user_resumes = Resume.objects.filter(user=request.user).select_related('personal_info')
    return render(request, 'dashboard.html', {
        'page_title': 'My Resumes – ResumeCraft AI',
        'resumes': user_resumes,
        'total_resumes': user_resumes.count(),
        'recent_resumes': user_resumes[:3],
    })


@login_required
def create_resume_view(request: HttpRequest):
    """Creates a new Resume owned by request.user and redirects into Wizard Step 1."""
    initial_template = request.GET.get('template', Resume.TEMPLATE_MODERN)
    valid_templates = {t[0] for t in Resume.TEMPLATE_CHOICES}
    if initial_template not in valid_templates:
        initial_template = Resume.TEMPLATE_MODERN

    if request.method == 'POST':
        form = ResumeTitleForm(request.POST)
        if form.is_valid():
            resume = form.save(commit=False)
            resume.user = request.user
            resume.save()
            PersonalInformation.objects.create(
                resume=resume,
                full_name=request.user.get_full_name() or request.user.username,
                email=request.user.email,
            )
            messages.success(request, f"Created '{resume.title}'. Complete the steps below!")
            return redirect('resumes:wizard_step', pk=resume.pk, step=1)
    else:
        default_name = request.user.get_full_name() or request.user.username
        form = ResumeTitleForm(initial={
            'title': f"{default_name}'s Resume",
            'template_name': initial_template,
        })

    return render(request, 'resumes/create_resume.html', {
        'form': form,
        'page_title': 'Create New Resume – ResumeCraft AI',
    })


@login_required
@require_POST
def create_sample_resume_view(request: HttpRequest):
    """Creates a realistic sample developer resume for the user to inspect/edit."""
    resume = Resume.objects.create(
        user=request.user,
        title='Sample Software Engineer Resume',
        template_name=Resume.TEMPLATE_MODERN,
    )
    PersonalInformation.objects.create(
        resume=resume,
        full_name=request.user.get_full_name() or 'Chirag Bhardwaj',
        professional_title='Full-Stack Python & Django Developer',
        email=request.user.email or 'chirag.dev@example.com',
        phone='+91 98765 43210',
        location='New Delhi, India',
        linkedin='https://linkedin.com/in/chirag-bhardwaj',
        github='https://github.com/chirag-dev',
        portfolio='https://chiragdev.io',
        professional_summary=(
            "Detail-oriented Computer Science undergraduate specializing in Python, Django, and PostgreSQL web architectures. "
            "Experienced in designing RESTful backends, responsive Bootstrap interfaces, and automated test suites. "
            "Passionate about shipping maintainable software solutions that solve real-world productivity problems."
        ),
        career_objective=(
            "Seeking a Software Engineer role to build scalable backend systems using Django and cloud-native databases."
        ),
    )
    Education.objects.create(
        resume=resume,
        degree='B.Tech in Computer Science & Engineering',
        institution='Delhi Technological University',
        location='New Delhi, India',
        start_year='2022',
        end_year='2026',
        cgpa='8.8 / 10.0',
        description='Relevant Coursework: Data Structures & Algorithms, DBMS, Operating Systems, Web Engineering.',
    )
    Experience.objects.create(
        resume=resume,
        company='CloudScale Labs',
        job_title='Backend Developer Intern',
        employment_type='Internship',
        start_date='May 2025',
        end_date='Aug 2025',
        responsibilities=(
            "Engineered normalized Django ORM models and REST endpoints for client analytics dashboards.\n"
            "Optimized slow PostgreSQL queries using select_related and database indexing.\n"
            "Automated unit and integration tests using Django TestCase."
        ),
        achievements="Reduced dashboard API response latency by 35% through query optimization.",
    )
    Project.objects.create(
        resume=resume,
        name='ResumeCraft AI – Intelligent SaaS Resume Builder',
        technologies='Python, Django, PostgreSQL, Google Gemini SDK, Bootstrap 5, xhtml2pdf',
        description=(
            "Architected a multi-step resume creation platform with 4 dynamic templates and A4 PDF generation.\n"
            "Integrated Google Gemini AI for summary writing, ATS diagnostics, and job description matching.\n"
            "Implemented strict user-level authorization, Django formsets, and WhiteNoise static delivery."
        ),
        github_url='https://github.com/chirag-dev/resumecraft-ai',
    )
    sample_skills = [
        (Skill.CATEGORY_LANGUAGES, 'Python'),
        (Skill.CATEGORY_LANGUAGES, 'JavaScript'),
        (Skill.CATEGORY_LANGUAGES, 'SQL'),
        (Skill.CATEGORY_FRAMEWORKS, 'Django'),
        (Skill.CATEGORY_FRAMEWORKS, 'Bootstrap 5'),
        (Skill.CATEGORY_DATABASES, 'PostgreSQL'),
        (Skill.CATEGORY_DATABASES, 'SQLite'),
        (Skill.CATEGORY_TOOLS, 'Git & GitHub'),
        (Skill.CATEGORY_TOOLS, 'Render'),
        (Skill.CATEGORY_SOFT, 'Problem Solving'),
        (Skill.CATEGORY_SOFT, 'Team Collaboration'),
    ]
    for cat, name in sample_skills:
        Skill.objects.create(resume=resume, category=cat, name=name)

    Certification.objects.create(
        resume=resume,
        name='Django Web Development Specialization',
        organization='Coursera',
        issue_date='Jan 2026',
    )
    AdditionalInformation.objects.create(
        resume=resume,
        section_type='Awards',
        title='Smart India Hackathon Regional Finalist',
        description='Led a 4-member team building an AI campus grievance platform.',
    )
    messages.success(request, "Sample resume created! Explore the 10-step wizard or switch templates.")
    return redirect('resumes:wizard_step', pk=resume.pk, step=10)


@login_required
@never_cache
def wizard_step_view(request: HttpRequest, pk: int, step: int = 1):
    """
    10-Step Resume Creation & Editing Wizard.
    Strictly verifies `user=request.user` on every step.
    """
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    personal_info, _ = PersonalInformation.objects.get_or_create(resume=resume)

    if step < 1 or step > 10:
        return redirect('resumes:wizard_step', pk=resume.pk, step=1)

    if step == 10:
        context = build_resume_context(resume, for_pdf=False)
        context.update({
            'page_title': f"Final Preview: {resume.title}",
            'steps': WIZARD_STEPS,
            'current_step': 10,
            'templates_catalog': ResumeTemplate.objects.filter(is_active=True),
            'template_file': get_template_path(resume.template_name),
        })
        return render(request, 'resumes/wizard_preview.html', context)

    form = None
    formset = None
    title_form = None
    templates_catalog = None

    if step == 1:
        if request.method == 'POST':
            form = PersonalInfoStepForm(request.POST, request.FILES, instance=personal_info)
            resume_title = request.POST.get('resume_title', '').strip()
            if resume_title:
                resume.title = resume_title[:200]
                resume.save(update_fields=['title', 'updated_at'])
            if form.is_valid():
                form.save()
                resume.save(update_fields=['updated_at'])
                messages.success(request, "Personal information saved.")
                next_step = int(request.POST.get('next_step', 2))
                return redirect('resumes:wizard_step', pk=resume.pk, step=next_step)
            messages.error(request, "Please fix the highlighted errors in Personal Information.")
        else:
            form = PersonalInfoStepForm(instance=personal_info)

    elif step == 2:
        if request.method == 'POST':
            form = SummaryStepForm(request.POST, instance=personal_info)
            if form.is_valid():
                form.save()
                resume.save(update_fields=['updated_at'])
                messages.success(request, "Summary & Career Objective saved.")
                next_step = int(request.POST.get('next_step', 3))
                return redirect('resumes:wizard_step', pk=resume.pk, step=next_step)
            messages.error(request, "Please fix the highlighted errors in Summary.")
        else:
            form = SummaryStepForm(instance=personal_info)

    elif step == 3:
        if request.method == 'POST':
            formset = EducationFormSet(request.POST, instance=resume)
            if formset.is_valid():
                formset.save()
                resume.save(update_fields=['updated_at'])
                messages.success(request, "Education entries saved.")
                next_step = int(request.POST.get('next_step', 4))
                return redirect('resumes:wizard_step', pk=resume.pk, step=next_step)
            messages.error(request, "Please ensure Degree and University/College are filled for each education entry.")
        else:
            formset = EducationFormSet(instance=resume)

    elif step == 4:
        if request.method == 'POST':
            formset = ExperienceFormSet(request.POST, instance=resume)
            if formset.is_valid():
                formset.save()
                resume.save(update_fields=['updated_at'])
                messages.success(request, "Work experience saved.")
                next_step = int(request.POST.get('next_step', 5))
                return redirect('resumes:wizard_step', pk=resume.pk, step=next_step)
            messages.error(request, "Please ensure Company Name and Job Title are filled for each experience entry.")
        else:
            formset = ExperienceFormSet(instance=resume)

    elif step == 5:
        if request.method == 'POST':
            formset = ProjectFormSet(request.POST, instance=resume)
            if formset.is_valid():
                formset.save()
                resume.save(update_fields=['updated_at'])
                messages.success(request, "Projects saved.")
                next_step = int(request.POST.get('next_step', 6))
                return redirect('resumes:wizard_step', pk=resume.pk, step=next_step)
            messages.error(request, "Please check your Project fields (Project Name and valid URLs).")
        else:
            formset = ProjectFormSet(instance=resume)

    elif step == 6:
        if request.method == 'POST':
            formset = SkillFormSet(request.POST, instance=resume)
            if formset.is_valid():
                formset.save()
                resume.save(update_fields=['updated_at'])
                messages.success(request, "Skills saved.")
                next_step = int(request.POST.get('next_step', 7))
                return redirect('resumes:wizard_step', pk=resume.pk, step=next_step)
            messages.error(request, "Please check your Skill entries.")
        else:
            formset = SkillFormSet(instance=resume)

    elif step == 7:
        if request.method == 'POST':
            formset = CertificationFormSet(request.POST, instance=resume)
            if formset.is_valid():
                formset.save()
                resume.save(update_fields=['updated_at'])
                messages.success(request, "Certifications saved.")
                next_step = int(request.POST.get('next_step', 8))
                return redirect('resumes:wizard_step', pk=resume.pk, step=next_step)
            messages.error(request, "Please check your Certification fields.")
        else:
            formset = CertificationFormSet(instance=resume)

    elif step == 8:
        if request.method == 'POST':
            formset = AdditionalInfoFormSet(request.POST, instance=resume)
            if formset.is_valid():
                formset.save()
                resume.save(update_fields=['updated_at'])
                messages.success(request, "Additional sections saved.")
                next_step = int(request.POST.get('next_step', 9))
                return redirect('resumes:wizard_step', pk=resume.pk, step=next_step)
            messages.error(request, "Please check your Additional Information fields.")
        else:
            formset = AdditionalInfoFormSet(instance=resume)

    elif step == 9:
        templates_catalog = ResumeTemplate.objects.filter(is_active=True)
        if request.method == 'POST':
            chosen_template = request.POST.get('template_name', resume.template_name)
            valid = {t[0] for t in Resume.TEMPLATE_CHOICES}
            if chosen_template in valid:
                resume.template_name = chosen_template
                resume.save(update_fields=['template_name', 'updated_at'])
                messages.success(request, f"Template switched to '{resume.template_display_name}'.")
            next_step = int(request.POST.get('next_step', 10))
            return redirect('resumes:wizard_step', pk=resume.pk, step=next_step)

    preview_ctx = build_resume_context(resume, for_pdf=False)
    preview_ctx.update({
        'page_title': f"Edit Resume: {resume.title} (Step {step}/10)",
        'resume': resume,
        'steps': WIZARD_STEPS,
        'current_step': step,
        'form': form,
        'formset': formset,
        'title_form': title_form,
        'templates_catalog': templates_catalog,
        'template_file': get_template_path(resume.template_name),
        'skill_categories': Skill.CATEGORY_CHOICES,
    })
    return render(request, 'resumes/wizard_step.html', preview_ctx)


@login_required
def preview_resume_view(request: HttpRequest, pk: int):
    """Full-page interactive resume preview with template switcher and PDF export."""
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    context = build_resume_context(resume, for_pdf=False)
    context.update({
        'page_title': f"Preview: {resume.title} – ResumeCraft AI",
        'template_file': get_template_path(resume.template_name),
        'templates_catalog': ResumeTemplate.objects.filter(is_active=True),
    })
    return render(request, 'resumes/preview.html', context)


@login_required
@xframe_options_sameorigin
def preview_raw_frame_view(request: HttpRequest, pk: int):
    """Renders the isolated HTML resume sheet inside a same-origin iframe for true-fidelity preview."""
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    context = build_resume_context(resume, for_pdf=False)
    return render(request, get_template_path(resume.template_name), context)


@login_required
@require_POST
def live_preview_sync_view(request: HttpRequest, pk: int, step: int):
    """
    Real-time AJAX endpoint for the wizard.
    - Autosaves Steps 1, 2, and 9 directly to the database when valid.
    - Renders live HTML preview (including in-progress formset drafts for Steps 3-8)
      so the right-hand template sheet updates instantly as the user types.
    """
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    personal_info, _ = PersonalInformation.objects.get_or_create(resume=resume)
    saved_to_db = False

    if step == 1:
        resume_title = request.POST.get('resume_title', '').strip()
        if resume_title:
            resume.title = resume_title[:200]
            resume.save(update_fields=['title', 'updated_at'])
        form = PersonalInfoStepForm(request.POST, request.FILES, instance=personal_info)
        if form.is_valid():
            form.save()
            resume.save(update_fields=['updated_at'])
            saved_to_db = True
        ctx = build_resume_context(resume, for_pdf=False) if saved_to_db else build_draft_resume_context(resume, 1, request.POST)

    elif step == 2:
        form = SummaryStepForm(request.POST, instance=personal_info)
        if form.is_valid():
            form.save()
            resume.save(update_fields=['updated_at'])
            saved_to_db = True
        ctx = build_resume_context(resume, for_pdf=False)

    elif step == 9:
        chosen = request.POST.get('template_name', '')
        valid = {t[0] for t in Resume.TEMPLATE_CHOICES}
        if chosen in valid:
            resume.template_name = chosen
            resume.save(update_fields=['template_name', 'updated_at'])
            saved_to_db = True
        ctx = build_resume_context(resume, for_pdf=False)

    else:
        ctx = build_draft_resume_context(resume, step, request.POST)

    rendered_html = render_to_string(get_template_path(resume.template_name), ctx)
    return JsonResponse({
        'success': True,
        'saved': saved_to_db,
        'template_label': resume.template_display_name,
        'html': rendered_html,
    })


@login_required
@require_POST
def change_template_view(request: HttpRequest, pk: int):
    """Switches a resume's visual template without modifying any resume content."""
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    chosen = request.POST.get('template_name', '')
    valid = {t[0] for t in Resume.TEMPLATE_CHOICES}
    if chosen in valid:
        resume.template_name = chosen
        resume.save(update_fields=['template_name', 'updated_at'])
        messages.success(request, f"Template updated to {resume.template_display_name}.")
    else:
        messages.error(request, "Invalid template selected.")

    next_url = request.POST.get('next')
    if next_url:
        return redirect(next_url)
    return redirect('resumes:preview', pk=resume.pk)


@login_required
def download_pdf_view(request: HttpRequest, pk: int):
    """Renders the resume with its selected template and returns an A4 PDF download."""
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    pdf_bytes, filename, err = render_resume_pdf(resume)
    if err or not pdf_bytes:
        messages.error(request, err or "Failed to generate PDF.")
        return redirect('resumes:preview', pk=resume.pk)

    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@login_required
@require_POST
def delete_resume_view(request: HttpRequest, pk: int):
    """Deletes a resume after verifying ownership."""
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    title = resume.title
    resume.delete()
    messages.success(request, f"Resume '{title}' deleted.")
    return redirect('resumes:dashboard')
