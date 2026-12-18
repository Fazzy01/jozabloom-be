from django.urls import path

from apps.careers.views import JobApplicationCreateView, VacancyListView

urlpatterns = [
    path("vacancies/", VacancyListView.as_view()),
    path("applications/", JobApplicationCreateView.as_view()),
]
