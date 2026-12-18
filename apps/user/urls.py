from django.urls import path

from apps.user.views import UserProfileView

urlpatterns = [
    path("profile/", UserProfileView.as_view()),
]
