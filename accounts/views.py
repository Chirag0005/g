"""
accounts/views.py
Handles registration, login (username or email), logout, and user account management.
"""

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpRequest
from django.shortcuts import redirect, render

from .forms import LoginForm, RegisterForm


def register_view(request: HttpRequest):
    """Registers a new user with hashed password, logs them in, and redirects to dashboard."""
    if request.user.is_authenticated:
        return redirect('resumes:dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            full_name = form.cleaned_data['full_name']
            parts = full_name.split(' ', 1)
            first_name = parts[0]
            last_name = parts[1] if len(parts) > 1 else ''

            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
                first_name=first_name,
                last_name=last_name,
            )
            login(request, user)
            messages.success(
                request,
                f"Welcome to ResumeCraft AI, {first_name or user.username}! Start building your resume."
            )
            return redirect('resumes:dashboard')
        else:
            messages.error(request, "Please fix the errors highlighted below.")
    else:
        form = RegisterForm()

    return render(request, 'authentication/register.html', {
        'form': form,
        'page_title': 'Sign Up – ResumeCraft AI',
    })


def login_view(request: HttpRequest):
    """Logs in an existing user via username or email."""
    if request.user.is_authenticated:
        return redirect('resumes:dashboard')

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            login_id = form.cleaned_data['login_id'].strip()
            password = form.cleaned_data['password']
            remember_me = form.cleaned_data.get('remember_me', False)

            auth_username = login_id
            if '@' in login_id:
                matched = User.objects.filter(email__iexact=login_id).first()
                if matched:
                    auth_username = matched.username

            user = authenticate(request, username=auth_username, password=password)
            if user is not None:
                if not user.is_active:
                    messages.error(request, "This account is inactive.")
                else:
                    request.session.set_expiry(1209600 if remember_me else 0)
                    login(request, user)
                    messages.success(request, f"Welcome back, {user.first_name or user.username}!")
                    return redirect(next_url or 'resumes:dashboard')
            else:
                messages.error(request, "Invalid username/email or password.")
    else:
        form = LoginForm()

    return render(request, 'authentication/login.html', {
        'form': form,
        'next': next_url,
        'page_title': 'Log In – ResumeCraft AI',
    })


def logout_view(request: HttpRequest):
    """Logs out the user and redirects to the landing page."""
    logout(request)
    messages.info(request, "You have been logged out securely.")
    return redirect('resumes:landing')


@login_required
def account_settings_view(request: HttpRequest):
    """Allows authenticated users to update their account name and email."""
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        if not email:
            messages.error(request, "Email cannot be empty.")
        elif User.objects.filter(email__iexact=email).exclude(pk=request.user.pk).exists():
            messages.error(request, "That email is already in use by another account.")
        else:
            parts = full_name.split(' ', 1)
            request.user.first_name = parts[0] if parts else ''
            request.user.last_name = parts[1] if len(parts) > 1 else ''
            request.user.email = email
            request.user.save()
            messages.success(request, "Account details updated successfully.")
            return redirect('accounts:profile')

    return render(request, 'authentication/profile.html', {
        'page_title': 'Account Settings – ResumeCraft AI',
    })
