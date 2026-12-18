from django.urls import path

from apps.journal.views import ArticleDetailView, ArticleListView

urlpatterns = [
    path("articles/", ArticleListView.as_view()),
    path("articles/<slug:slug>/", ArticleDetailView.as_view()),
]
