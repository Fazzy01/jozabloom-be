from django.urls import path

from apps.careers.views import (
    AdminJobApplicationCVView,
    AdminJobApplicationListView,
    AdminVacancyDetailView,
    AdminVacancyListView,
    JobApplicationCreateView,
    VacancyListView,
)

urlpatterns = [
    path("vacancies/", VacancyListView.as_view()),
    path("applications/", JobApplicationCreateView.as_view()),
    path("admin/vacancies/", AdminVacancyListView.as_view()),
    path("admin/vacancies/<int:pk>/", AdminVacancyDetailView.as_view()),
    path("admin/applications/", AdminJobApplicationListView.as_view()),
    path("admin/applications/<int:pk>/cv/", AdminJobApplicationCVView.as_view()),
]
