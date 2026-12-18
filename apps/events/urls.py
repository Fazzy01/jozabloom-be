from django.urls import path

from apps.events.views import (
    AdminEventDetailView,
    AdminEventListCreateView,
    PastEventListView,
    ProgrammeConceptListView,
    UpcomingEventListView,
)

urlpatterns = [
    path("upcoming/", UpcomingEventListView.as_view()),
    path("past/", PastEventListView.as_view()),
    path("concepts/", ProgrammeConceptListView.as_view()),
    path("admin/events/", AdminEventListCreateView.as_view()),
    path("admin/events/<int:pk>/", AdminEventDetailView.as_view()),
]
