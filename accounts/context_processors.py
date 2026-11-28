def user_role(request):
    """Expose the logged-in user's role to every template as {{ role }}."""
    user = getattr(request, 'user', None)
    if user is not None and user.is_authenticated:
        return {'role': user.role}
    return {'role': None}
