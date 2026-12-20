from django.urls import path

from apps.user.views import AdminImageUploadView, UserProfileView

urlpatterns = [
    path("profile/", UserProfileView.as_view()),
    path("admin/uploads/", AdminImageUploadView.as_view()),
]
