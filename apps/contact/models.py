from django.db import models

from services.utils.abstracts import BaseModel


class ContactMessage(BaseModel):
    """A message submitted from the public Contact Us page."""

    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    subject = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name} — {self.subject or self.message[:40]}"
