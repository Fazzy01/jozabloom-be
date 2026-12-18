from django.db import models

from services.utils.abstracts import BaseModel


class Article(BaseModel):
    slug = models.SlugField(max_length=220, unique=True)
    title = models.CharField(max_length=250)
    excerpt = models.CharField(max_length=300, blank=True)
    content = models.TextField(blank=True)
    image = models.URLField(max_length=500, null=True, blank=True)
    published_at = models.DateField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-published_at"]

    def __str__(self):
        return self.title
