from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class MyUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        # Superuser = admin dyal l-plateforme. Bla hada, createsuperuser kay-khlli role=agent.
        extra_fields.setdefault("role", MyUser.Role.ADMIN)
        return super().create_superuser(username, email, password, **extra_fields)


class MyUser(AbstractUser):
    """
    Trade-off: AbstractUser (username/email/password/is_staff... jahzin) vs AbstractBaseUser
    (kolchi b yddk). Khtart AbstractUser: a9al code, a9al bugs. N-zidou ghir li ktsarna: role w hiérarchie.
    Lazem t-3ref l-user model mn l-bdya: tbdilo b3d ma t-créer DB s3ib bzzaf.
    """

    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        HEAD = "head_of_department", "Head of Department"
        AGENT = "agent", "Agent"

    # Default = a9al privilège (least privilege). Mchi admin b ghalat.
    role = models.CharField(max_length=30, choices=Role.choices, default=Role.AGENT, db_index=True)
    # Hiérarchie: agent -> head. FK 3la nafs table; SET_NULL bach hadf head mayms7ch l-agents.
    reporting_to = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="subordinates",
        limit_choices_to={"role": "head_of_department"},
    )

    phone = models.CharField(max_length=30, blank=True)
    # A person belongs to at most one company. SET_NULL: deleting a company never deletes people.
    company = models.ForeignKey("companies.Company", null=True, blank=True, on_delete=models.SET_NULL, related_name="members")

    objects = MyUserManager()

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN

    @property
    def is_head(self) -> bool:
        return self.role == self.Role.HEAD

    @property
    def is_agent(self) -> bool:
        return self.role == self.Role.AGENT
