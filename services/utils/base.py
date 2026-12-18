import logging

from django.db.models import QuerySet
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import BasePermission, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication

from services.custom_errors import DRFValidationError
from services.utils.pagination import CustomPaginator


def error_message_formatter(serializer_errors):
    """Formats serializer error messages to a flat dictionary."""
    error_dict = {}
    for name, message in serializer_errors.items():
        if isinstance(message, dict):
            error_dict.update(
                {name: {k: f"{v[0]}" for k, v in message.items()}}
            )
        else:
            error_dict.update({name: f"{message[0]}"})
    return error_dict


class CustomFilter(DjangoFilterBackend):
    def get_filterset_kwargs(self, request, queryset, view):
        kwargs = super().get_filterset_kwargs(request, queryset, view)
        if hasattr(view, "get_filterset_kwargs"):
            kwargs.update(view.get_filterset_kwargs())
        return kwargs


class BaseNoAuthViewSet(GenericAPIView):
    """A plain, unauthenticated endpoint (login, registration, public reads)."""

    serializer_class = None
    logger_name = "default"

    def logger(self):
        return logging.getLogger(self.logger_name)

    @staticmethod
    def get_data(request) -> dict:
        return request.data if isinstance(request.data, dict) else request.data.dict()

    def validate_serializer_data(self, serializer):
        serializer = serializer(data=self.get_data(self.request))
        if serializer.is_valid() is False:
            raise DRFValidationError(detail=error_message_formatter(serializer.errors))
        return serializer.validated_data

    @staticmethod
    def generic_response(data, status_code=status.HTTP_200_OK):
        return Response(data, status=status_code)


class AbstractBaseViewSet:
    custom_filter_class = CustomFilter()
    search_backends = SearchFilter()
    order_backend = OrderingFilter()
    filter_backends = [SearchFilter, DjangoFilterBackend]
    paginator_class = CustomPaginator()
    logger_name = "default"

    def logger(self):
        return logging.getLogger(self.logger_name)

    @staticmethod
    def get_data(request) -> dict:
        return request.data if isinstance(request.data, dict) else request.data.dict()

    @staticmethod
    def generic_response(data: dict, status_code=status.HTTP_200_OK):
        return Response(data, status=status_code)


class BaseGenericAPIView(GenericAPIView, AbstractBaseViewSet):
    """
    Generic list/retrieve view with search, ordering and pagination baked in.
    Set `list_read_serializer` / `detail_read_serializer` on the subclass.
    """

    detail_read_serializer = None
    list_read_serializer = None
    create_serializer = None
    patch_serializer = None

    def get_queryset(self):
        return QuerySet().none()

    def validate_serializer_data(self, serializer):
        serializer = serializer(data=self.get_data(self.request))
        if serializer.is_valid() is False:
            raise DRFValidationError(detail=error_message_formatter(serializer.errors))
        return serializer.validated_data

    def validate_partial_serializer_data(self, serializer):
        """Same validation as create, but every field is optional — for PATCH."""
        serializer = serializer(data=self.get_data(self.request), partial=True)
        if serializer.is_valid() is False:
            raise DRFValidationError(detail=error_message_formatter(serializer.errors))
        return serializer.validated_data

    def delete_instance(self, instance):
        """Override to route deletion through an app's action-layer function."""
        instance.delete()

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.delete_instance(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request, *args, **kwargs):
        return self.destroy(request, *args, **kwargs)

    def get_list(self, queryset):
        if "search" in self.request.query_params:
            queryset = self.search_backends.filter_queryset(
                request=self.request, queryset=queryset, view=self
            )
        elif self.request.query_params:
            queryset = self.custom_filter_class.filter_queryset(
                request=self.request, queryset=queryset, view=self
            )
        if "ordering" in self.request.query_params:
            queryset = self.order_backend.filter_queryset(
                request=self.request, queryset=queryset, view=self
            )
        return queryset

    def get_paginated_data(self, queryset, serializer_class):
        return self.paginator_class.generate_response(queryset, serializer_class, self.request)

    def get_serializer_class(self):
        lookup_url_kwarg = self.lookup_url_kwarg or self.lookup_field
        if lookup_url_kwarg in self.kwargs:
            return self.detail_read_serializer
        return self.list_read_serializer

    def get(self, request, *args, **kwargs):
        if self.lookup_url_kwarg in self.kwargs:
            return self.retrieve(request, *args, **kwargs)
        return self.list(request, *args, **kwargs)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        queryset = self.get_list(queryset)
        serializer_class = self.get_serializer_class()
        paginated_data = self.get_paginated_data(queryset, serializer_class)
        return self.generic_response(paginated_data)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        data = self.get_serializer_class()(instance, context={"request": request}).data
        return self.generic_response(data)


class AuthenticatedGenericAPIView(BaseGenericAPIView, AbstractBaseViewSet):
    """Requires a logged-in user (any role) — customer-facing authenticated endpoints."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return QuerySet().none()


class AdminGenericAPIView(BaseGenericAPIView, AbstractBaseViewSet):
    """Requires staff/admin — CMS-style management endpoints."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get_queryset(self):
        return QuerySet().none()


class IsSuperAdmin(BasePermission):
    """Allows access only to Django superusers (UserProfile.role = Super_Admin)."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_superuser)


class SuperAdminGenericAPIView(BaseGenericAPIView, AbstractBaseViewSet):
    """Requires a super admin — highest-privilege, cross-cutting endpoints (e.g. viewing all bookings/orders)."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        return QuerySet().none()
