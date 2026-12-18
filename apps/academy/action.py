from apps.academy.models import Enrolment


def create_enrolment(data):
    return Enrolment.objects.create(**data)


def update_course(course, data):
    for key, value in data.items():
        setattr(course, key, value)
    course.save()
    return course


def delete_course(course):
    course.delete()
