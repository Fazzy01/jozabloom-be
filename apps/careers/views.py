from django.utils import timezone
from rest_framework import status

from apps.careers.models import JobApplication, Vacancy
from apps.careers.serializer import (
    JobApplicationCreateSerializer,
    JobApplicationSerializer,
    VacancySerializer,
)
from services.utils.base import BaseNoAuthViewSet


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
