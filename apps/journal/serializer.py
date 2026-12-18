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
