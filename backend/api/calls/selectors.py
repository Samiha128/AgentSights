from users.models import MyUser

from .models import Call


def calls_visible_to(user: MyUser):
    """
    L-blasa l-WA7DA li kat-qrr chkon ychouf chno. Kol view katsta3mlha.
    3lach hna? Ila kol view kat-ktb l-condition dyalha, f nhar chi wa7da ghadi t-nsa
    => user kaychouf data dyal ghirou. Hadi hiya a-khta2 l-akbar f les apps multi-rôles.
    """
    qs = Call.objects.select_related("agent")
    if user.role == MyUser.Role.ADMIN:
        return qs
    if user.role == MyUser.Role.HEAD:
        return qs.filter(agent__reporting_to=user)
    return qs.filter(agent=user)
