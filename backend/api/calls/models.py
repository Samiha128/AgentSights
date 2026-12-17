import os
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


def recording_path(instance, filename: str) -> str:
    """
    Ma n-3tmdoch 3la smiya dyal l-user: kayn path traversal ("../../x"), collisions ("a.wav" mrtayn),
    w données personnelles f smiya ("Ahmed_Karim_0612.wav"). UUID + dossiers b l-chhar
    (bach dossier wahed ma ywlli fih 100k fichier).
    L-smiya l-asliya kat-tkhzn f DB (original_filename).
    """
    ext = os.path.splitext(filename)[1].lower()
    return f"call_recordings/{timezone.now():%Y/%m}/{uuid.uuid4().hex}{ext}"


class Call(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    # PROTECT (machi CASCADE): ila t7yed agent, ma n-mssho-ch les appels dyalo b sskot.
    # L-appels = données métier; l-hdf khass ykon qrar wadih (désactiver l-agent, machi l-hdf).
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="calls")

    audio_file = models.FileField(upload_to=recording_path)
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveBigIntegerField(help_text="bytes")
    # Empreinte dyal l-contenu: kaykshef nafs l-appel upload mrtayn (cost d l-AI!).
    content_hash = models.CharField(max_length=64)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    error_message = models.TextField(blank=True)
    duration_sec = models.PositiveIntegerField(null=True, blank=True)

    # عدد مرات الاستحواذ على المهمة. سقف المحاولات يحمينا من ملف "سام" يقتل العامل كل مرة.
    attempts = models.PositiveSmallIntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    # Placeholder: nfss l-qarar l-architectural dyal JSON ghadi nt-3amlo m3ah f Phase 3,
    # mnin n-chouf l-natayj dyal l-AI.
    results = models.JSONField(null=True, blank=True)

    # Live progress while processing (current step, per-step status/time, transcription %). See ai/progress.py.
    progress = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            # Requête l-akthar tkrar: "appels dyal agent X, l-jdad lwl".
            models.Index(fields=["agent", "-created_at"]),
            # cleanup_stuck_calls w queue-status: "chno f processing?"
            models.Index(fields=["status", "updated_at"]),
        ]
        constraints = [
            # Dernière ligne dyal difa3: ila jat 2 requêtes f nafs l-wa9t, DB hiya li t-7sm.
            models.UniqueConstraint(fields=["agent", "content_hash"], name="uniq_call_per_agent_hash"),
        ]

    def __str__(self):
        return f"Call #{self.pk} ({self.status})"
