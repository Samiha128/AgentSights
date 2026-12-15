from django.db import models


class Company(models.Model):
    """A customer company whose people use the platform. Users point to it (User.company)."""

    name = models.CharField(max_length=200, unique=True)
    industry = models.CharField(max_length=100, blank=True)
    address = models.CharField(max_length=300, blank=True)
    phone_number = models.CharField(max_length=30, blank=True)
    purpose = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "companies"

    def __str__(self):
        return self.name
