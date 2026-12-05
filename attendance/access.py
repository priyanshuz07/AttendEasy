from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

TEACHER_GROUP = "Teachers"


def is_teacher(user):
    return user.is_active and user.groups.filter(name=TEACHER_GROUP).exists()


def teacher_required(view):
    @login_required
    @wraps(view)
    def protected(request, *args, **kwargs):
        if not is_teacher(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return protected
