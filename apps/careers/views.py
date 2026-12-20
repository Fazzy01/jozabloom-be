import os

from django.http import FileResponse
from django.utils import timezone
from rest_framework import status

from apps.careers.models import JobApplication, Vacancy
from apps.careers.serializer import (
    JobApplicationAdminSerializer,
    JobApplicationCreateSerializer,
    JobApplicationSerializer,
    VacancyAdminSerializer,
    VacancySerializer,
)
from services.custom_errors import ObjectNotFoundException
from services.utils.admin_crud import admin_crud_views
from services.utils.base import BaseNoAuthViewSet, SuperAdminGenericAPIView


class VacancyListView(BaseNoAuthViewSet):
    serializer_class = VacancySerializer

    def get(self, request, *args, **kwargs):
        vacancies = Vacancy.objects.filter(is_active=True, closing_date__gte=timezone.now().date())
        return self.generic_response(self.serializer_class(vacancies, many=True).data)


class JobApplicationCreateView(BaseNoAuthViewSet):
    serializer_class = JobApplicationCreateSerializer

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.serializer_class)
        application = JobApplication.objects.create(**data)
        return self.generic_response(
            {
                "message": "Application submitted successfully",
                "application": JobApplicationSerializer(application).data,
            },
            status_code=status.HTTP_201_CREATED,
        )


AdminVacancyListView, AdminVacancyDetailView = admin_crud_views(
    queryset=Vacancy.objects.order_by("-closing_date", "title"),
    serializer=VacancyAdminSerializer,
    label="Vacancy",
    filterset_fields=["is_active"],
    search_fields=["title", "location"],
)


class AdminJobApplicationListView(SuperAdminGenericAPIView):
    list_read_serializer = JobApplicationAdminSerializer
    filterset_fields = ["vacancy"]
    search_fields = ["full_name", "email"]

    def get_queryset(self):
        return JobApplication.objects.select_related("vacancy").order_by("-created_at")

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)


class AdminJobApplicationCVView(SuperAdminGenericAPIView):
    """CVs are personal data: only downloadable here, by a logged-in super admin — never
    served publicly from /media/ (Nginx blocks /media/careers/)."""

    def get_queryset(self):
        return JobApplication.objects.all()

    def get(self, request, *args, **kwargs):
        application = self.get_object()
        if not application.cv:
            raise ObjectNotFoundException("This application has no CV attached")
        try:
            handle = application.cv.open("rb")
        except FileNotFoundError:
            raise ObjectNotFoundException("The CV file is missing on the server")
        return FileResponse(handle, as_attachment=True, filename=os.path.basename(application.cv.name))
