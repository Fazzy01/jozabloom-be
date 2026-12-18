from django.urls import path

from apps.contact.views import (
    AdminContactMessageDetailView,
    AdminContactMessageListView,
    ContactMessageCreateView,
)

urlpatterns = [
    path("messages/", ContactMessageCreateView.as_view()),
    path("admin/messages/", AdminContactMessageListView.as_view()),
    path("admin/messages/<int:pk>/", AdminContactMessageDetailView.as_view()),
]
