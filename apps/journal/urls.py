from django.urls import path

from apps.journal.views import AdminArticleDetailView, AdminArticleListView, ArticleDetailView, ArticleListView

urlpatterns = [
    path("articles/", ArticleListView.as_view()),
    path("articles/<slug:slug>/", ArticleDetailView.as_view()),
    path("admin/articles/", AdminArticleListView.as_view()),
    path("admin/articles/<int:pk>/", AdminArticleDetailView.as_view()),
]
