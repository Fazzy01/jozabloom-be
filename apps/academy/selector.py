from apps.academy.models import Course, Educator


def filter_courses(**kwargs):
    return Course.objects.filter(is_active=True, **kwargs).select_related("educator")


def select_course_by_code(code):
    return Course.objects.filter(code=code, is_active=True).first()


def filter_educators(**kwargs):
    return Educator.objects.filter(is_active=True, **kwargs)
