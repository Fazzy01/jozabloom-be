from apps.journal.models import Article
from apps.journal.serializer import ArticleAdminSerializer, ArticleDetailSerializer, ArticleListSerializer
from services.utils.admin_crud import admin_crud_views
from services.custom_errors import ObjectNotFoundException
from services.utils.base import BaseNoAuthViewSet


class ArticleListView(BaseNoAuthViewSet):
    serializer_class = ArticleListSerializer

    def get(self, request, *args, **kwargs):
        articles = Article.objects.filter(is_active=True)
        return self.generic_response(self.serializer_class(articles, many=True).data)


class ArticleDetailView(BaseNoAuthViewSet):
    serializer_class = ArticleDetailSerializer

    def get(self, request, slug, *args, **kwargs):
        article = Article.objects.filter(slug=slug, is_active=True).first()
        if not article:
            raise ObjectNotFoundException("Article not found")
        return self.generic_response(self.serializer_class(article).data)


AdminArticleListView, AdminArticleDetailView = admin_crud_views(
    queryset=Article.objects.order_by("-published_at", "-created_at"),
    serializer=ArticleAdminSerializer,
    label="Article",
    filterset_fields=["is_active"],
    search_fields=["title", "excerpt"],
)
