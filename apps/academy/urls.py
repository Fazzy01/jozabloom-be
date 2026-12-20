from django.urls import path

from apps.academy.views import (
    AdminEducatorDetailView,
    AdminEducatorListView,
    AdminCourseDetailView,
    AdminCourseListCreateView,
    CourseDetailView,
    CourseListView,
    EducatorListView,
    EnrolmentCreateView,
)

urlpatterns = [
    path("courses/", CourseListView.as_view()),
    path("courses/<str:code>/", CourseDetailView.as_view()),
    path("educators/", EducatorListView.as_view()),
    path("enrolments/", EnrolmentCreateView.as_view()),
    path("admin/courses/", AdminCourseListCreateView.as_view()),
    path("admin/courses/<int:pk>/", AdminCourseDetailView.as_view()),
    path("admin/educators/", AdminEducatorListView.as_view()),
    path("admin/educators/<int:pk>/", AdminEducatorDetailView.as_view()),
]
