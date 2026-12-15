from .models import MyUser


def users_visible_to(user: MyUser):
    """The ONE place that decides which users someone may see (same idea as calls_visible_to)."""
    if user.role == MyUser.Role.ADMIN:
        return MyUser.objects.all()
    if user.role == MyUser.Role.HEAD:
        return MyUser.objects.filter(pk=user.pk) | MyUser.objects.filter(reporting_to=user)
    return MyUser.objects.filter(pk=user.pk)
