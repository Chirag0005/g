"""
ai_assistant/urls.py
"""

from django.urls import path
from . import views

app_name = 'ai_assistant'

urlpatterns = [
    path('summary/', views.ai_summary_view, name='summary'),
    path('improve-project/', views.ai_improve_project_view, name='improve_project'),
    path('improve-experience/', views.ai_improve_experience_view, name='improve_experience'),
    path('suggest-skills/', views.ai_suggest_skills_view, name='suggest_skills'),
    path('ats-analyze/', views.ai_ats_analyze_view, name='ats_analyze'),
    path('job-match/', views.ai_job_match_view, name='job_match'),
]
