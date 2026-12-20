"""
Standard super-admin CRUD endpoints for simple CMS tables (professionals, educators, articles,
vacancies, shop categories...). One ModelSerializer handles both reading and writing.

    ListView, DetailView = admin_crud_views(
        queryset=Professional.objects.order_by("order", "name"),
        serializer=ProfessionalAdminSerializer,
        label="Professional",
        filterset_fields=["is_active"],
        search_fields=["name", "role"],
    )

ListView:   GET (paginated, ?search=, filters, ?ordering=)  POST (create)
DetailView: GET  PATCH (partial update)  DELETE
"""
from django.db.models import ProtectedError
from rest_framework import status

from services.custom_errors import DRFValidationError, ValidationError
from services.utils.base import SuperAdminGenericAPIView, error_message_formatter


def admin_crud_views(*, queryset, serializer, label, filterset_fields=(), search_fields=()):
    def validated(view, instance=None, partial=False):
        s = serializer(instance, data=view.get_data(view.request), partial=partial, context={"request": view.request})
        if not s.is_valid():
            raise DRFValidationError(detail=error_message_formatter(s.errors))
        return s

    class ListView(SuperAdminGenericAPIView):
        list_read_serializer = serializer

        def get_queryset(self):
            return queryset.all()

        def get(self, request, *args, **kwargs):
            return self.list(request, *args, **kwargs)

        def post(self, request, *args, **kwargs):
            obj = validated(self).save()
            return self.generic_response(
                {"message": f"{label} created successfully", "item": serializer(obj, context={"request": request}).data},
                status_code=status.HTTP_201_CREATED,
            )

    class DetailView(SuperAdminGenericAPIView):
        detail_read_serializer = serializer

        def get_queryset(self):
            return queryset.all()

        def patch(self, request, *args, **kwargs):
            obj = validated(self, instance=self.get_object(), partial=True).save()
            return self.generic_response(
                {"message": f"{label} updated successfully", "item": serializer(obj, context={"request": request}).data}
            )

        def delete_instance(self, instance):
            try:
                instance.delete()
            except ProtectedError:
                raise ValidationError(
                    f"This {label.lower()} is still in use, so it can't be deleted — deactivate it instead."
                )

    ListView.filterset_fields = list(filterset_fields)
    ListView.search_fields = list(search_fields)
    ListView.__name__ = f"Admin{label.replace(' ', '')}ListView"
    DetailView.__name__ = f"Admin{label.replace(' ', '')}DetailView"
    return ListView, DetailView


def unique_slug(model, text, *, field="slug", max_length=200, fallback="item"):
    """Slug from `text`, made unique within `model` by appending -2, -3..."""
    from django.utils.text import slugify

    base = slugify(text)[: max_length - 6] or fallback
    slug, n = base, 1
    while model.objects.filter(**{field: slug}).exists():
        n += 1
        slug = f"{base}-{n}"
    return slug
