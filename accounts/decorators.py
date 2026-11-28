from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def group_required(*group_names, allow_superuser=True):
    """Allow access only to logged-in users in one of `group_names`.

    Anonymous users are redirected to login; logged-in users without the
    right group get a 403 Forbidden response.
    """
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if (allow_superuser and user.is_superuser) or user.groups.filter(name__in=group_names).exists():
                return view_func(request, *args, **kwargs)
            raise PermissionDenied
        return _wrapped
    return decorator
