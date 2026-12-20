"""
Housekeeping for admin-uploaded images (saved under MEDIA_ROOT/uploads/ by AdminImageUploadView).

Records store images as plain URLs, so an upload can be referenced by any model's `image`
field. When a record's image is replaced or the record is deleted, the old file is removed
from disk, but only if it is one of our own uploads and nothing else still points at it.
Pasted links to other sites are never touched.
"""
from urllib.parse import urlparse

from django.apps import apps
from django.conf import settings
from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_save

# (app_label, model_name) of every model with an `image` URL field.
IMAGE_MODELS = [
    ("shop", "Product"),
    ("academy", "Educator"),
    ("academy", "Course"),
    ("salon", "Professional"),
    ("events", "Event"),
    ("journal", "Article"),
]

UPLOAD_PREFIX = "uploads/"


def upload_path(url):
    """Storage path ("uploads/2026/12/abc.jpg") if `url` is one of our uploads, else None."""
    if not url:
        return None
    path = urlparse(url).path
    media = settings.MEDIA_URL if settings.MEDIA_URL.startswith("/") else f"/{settings.MEDIA_URL}"
    if not path.startswith(media):
        return None
    rel = path[len(media):]
    if not rel.startswith(UPLOAD_PREFIX) or ".." in rel:
        return None
    return rel


def image_models():
    return [apps.get_model(app_label, name) for app_label, name in IMAGE_MODELS]


def is_referenced(rel_path):
    """True if any record's image URL still points at this upload (whatever host it was saved with)."""
    suffix = f"{settings.MEDIA_URL.rstrip('/')}/{rel_path}"
    return any(model.objects.filter(image__endswith=suffix).exists() for model in image_models())


def delete_upload_if_unused(url):
    rel = upload_path(url)
    if rel and not is_referenced(rel) and default_storage.exists(rel):
        default_storage.delete(rel)


def _remember_old_image(sender, instance, **kwargs):
    if instance.pk:
        instance._old_image = sender.objects.filter(pk=instance.pk).values_list("image", flat=True).first()


def _cleanup_replaced_image(sender, instance, created, **kwargs):
    old = getattr(instance, "_old_image", None)
    if old and old != instance.image:
        transaction.on_commit(lambda: delete_upload_if_unused(old))


def _cleanup_deleted_image(sender, instance, **kwargs):
    if instance.image:
        image = instance.image
        transaction.on_commit(lambda: delete_upload_if_unused(image))


def connect_upload_cleanup():
    for model in image_models():
        uid = f"upload-cleanup-{model._meta.label}"
        pre_save.connect(_remember_old_image, sender=model, dispatch_uid=f"{uid}-pre")
        post_save.connect(_cleanup_replaced_image, sender=model, dispatch_uid=f"{uid}-post")
        post_delete.connect(_cleanup_deleted_image, sender=model, dispatch_uid=f"{uid}-del")
