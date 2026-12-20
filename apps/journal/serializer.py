from rest_framework import serializers

from apps.journal.models import Article


class ArticleListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Article
        fields = ["slug", "title", "excerpt", "image", "published_at"]


class ArticleDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Article
        fields = ["slug", "title", "excerpt", "content", "image", "published_at"]


class ArticleAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Article
        fields = ["id", "slug", "title", "excerpt", "content", "image", "published_at", "is_active", "created_at"]
        extra_kwargs = {"slug": {"required": False}, "published_at": {"required": False}}

    def validate(self, attrs):
        from django.utils import timezone

        from services.utils.admin_crud import unique_slug

        if not self.instance:
            if not attrs.get("slug"):
                attrs["slug"] = unique_slug(Article, attrs.get("title", ""), max_length=220, fallback="article")
            attrs.setdefault("published_at", timezone.localdate())
        return attrs
