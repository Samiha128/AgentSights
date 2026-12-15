from django.conf import settings
from django.db import models


class Report(models.Model):
    class Type(models.TextChoices):
        WEEKLY = "weekly", "Weekly"
        MONTHLY = "monthly", "Monthly"

    # PROTECT like Call.agent: reports are business history, deactivate the agent instead of deleting.
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reports")
    generated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    type = models.CharField(max_length=10, choices=Type.choices)
    period_start = models.DateField()
    period_end = models.DateField()
    # Frozen snapshot of build_report() + the summaries. A report must not change when old calls are re-analysed:
    # the manager read THIS version. Regenerating the same period overwrites it on purpose (see the unique constraint).
    data = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-period_end", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["agent", "type", "period_start", "period_end"], name="one_report_per_agent_period"),
            models.CheckConstraint(condition=models.Q(period_start__lte=models.F("period_end")), name="report_period_is_ordered"),
        ]
        indexes = [models.Index(fields=["agent", "-period_end"])]
