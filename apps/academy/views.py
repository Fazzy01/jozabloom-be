from apps.academy.models import Educator
from apps.academy.serializer import EducatorAdminSerializer
from services.utils.admin_crud import admin_crud_views
from rest_framework import status

from apps.academy.action import create_enrolment, delete_course, update_course
from apps.academy.models import Course
from apps.academy.selector import filter_courses, filter_educators, select_course_by_code
from apps.academy.serializer import (
    CourseAdminSerializer,
    CourseCreateSerializer,
    CourseSerializer,
    EducatorSerializer,
    EnrolmentCreateSerializer,
    EnrolmentSerializer,
)
from services.custom_errors import ObjectNotFoundException
from services.utils.base import BaseGenericAPIView, BaseNoAuthViewSet, SuperAdminGenericAPIView


class CourseListView(BaseGenericAPIView):
    list_read_serializer = CourseSerializer

    def get_queryset(self):
        return filter_courses()

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)


class CourseDetailView(BaseNoAuthViewSet):
    serializer_class = CourseSerializer

    def get(self, request, code, *args, **kwargs):
        course = select_course_by_code(code)
        if not course:
            raise ObjectNotFoundException("Course not found")
        return self.generic_response(self.serializer_class(course).data)


class AdminCourseListCreateView(SuperAdminGenericAPIView):
    serializer_class = CourseCreateSerializer
    list_read_serializer = CourseAdminSerializer
    filterset_fields = ["type", "level", "is_active"]

    def get_queryset(self):
        return Course.objects.all().select_related("educator").order_by("-created_at")

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.serializer_class)
        course = Course.objects.create(**data)
        return self.generic_response(
            {"message": "Course created successfully", "course": CourseAdminSerializer(course).data},
            status_code=status.HTTP_201_CREATED,
        )


class AdminCourseDetailView(SuperAdminGenericAPIView):
    serializer_class = CourseCreateSerializer
    detail_read_serializer = CourseAdminSerializer

    def get_queryset(self):
        return Course.objects.all().select_related("educator")

    def patch(self, request, *args, **kwargs):
        course = self.get_object()
        data = self.validate_partial_serializer_data(self.serializer_class)
        course = update_course(course, data)
        return self.generic_response(
            {"message": "Course updated successfully", "course": CourseAdminSerializer(course).data}
        )

    def delete_instance(self, instance):
        delete_course(instance)


class EducatorListView(BaseNoAuthViewSet):
    serializer_class = EducatorSerializer

    def get(self, request, *args, **kwargs):
        educators = filter_educators()
        return self.generic_response(self.serializer_class(educators, many=True).data)


class EnrolmentCreateView(BaseNoAuthViewSet):
    serializer_class = EnrolmentCreateSerializer

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.serializer_class)
        enrolment = create_enrolment(data)
        return self.generic_response(
            {
                "message": "Enrolment received successfully",
                "enrolment": EnrolmentSerializer(enrolment).data,
            },
            status_code=status.HTTP_201_CREATED,
        )


AdminEducatorListView, AdminEducatorDetailView = admin_crud_views(
    queryset=Educator.objects.order_by("order", "name"),
    serializer=EducatorAdminSerializer,
    label="Educator",
    filterset_fields=["is_active"],
    search_fields=["name", "speciality"],
)
