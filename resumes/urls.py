"""
resumes/urls.py
"""

from django.urls import path
from . import views

app_name = 'resumes'

urlpatterns = [
    path('', views.landing_page, name='landing'),
    path('templates/', views.templates_gallery, name='templates_gallery'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('resumes/create/', views.create_resume_view, name='create_resume'),
    path('resumes/create-sample/', views.create_sample_resume_view, name='create_sample_resume'),
    path('resumes/<int:pk>/step/<int:step>/', views.wizard_step_view, name='wizard_step'),
    path('resumes/<int:pk>/live-preview/<int:step>/', views.live_preview_sync_view, name='live_preview_sync'),
    path('resumes/<int:pk>/preview/', views.preview_resume_view, name='preview'),
    path('resumes/<int:pk>/frame/', views.preview_raw_frame_view, name='preview_frame'),
    path('resumes/<int:pk>/change-template/', views.change_template_view, name='change_template'),
    path('resumes/<int:pk>/download-pdf/', views.download_pdf_view, name='download_pdf'),
    path('resumes/<int:pk>/delete/', views.delete_resume_view, name='delete_resume'),
]
