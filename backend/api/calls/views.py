import logging

from django.conf import settings
from django.core.files.storage import default_storage
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, FloatField, Q
from django.db.models.fields.json import KT
from django.db.models.functions import Cast
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from . import demo
from .models import Call
from .permissions import IsAgent
from .selectors import calls_visible_to
from .serializers import CallDetailSerializer, CallSerializer, CallStatusSerializer, CallUploadSerializer
from .tasks import enqueue_analysis
from .validators import sha256_of

log = logging.getLogger(__name__)


class UploadCallView(APIView):
    permission_classes = [IsAgent]
    parser_classes = [MultiPartParser]  # json ma kaytqbl-ch fichier; hadi hiya l-7ala l-wa7da

    def post(self, request):
        serializer = CallUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)  # 400 + رسالة واضحة
        upload = serializer.validated_data["audio_file"]

        # حصة لكل وكيل: وكيل واحد لا يستطيع إغراق الطابور وتأخير الجميع.
        active = Call.objects.filter(
            agent=request.user, status__in=[Call.Status.PENDING, Call.Status.PROCESSING]
        ).count()
        if active >= settings.MAX_ACTIVE_CALLS_PER_AGENT:
            return Response(
                {"error": "Too many recordings are being processed. Please wait for some to finish."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
                headers={"Retry-After": "60"},
            )

        digest = sha256_of(upload)
        existing = self._find_existing(request.user, digest)
        if existing:
            return self._duplicate(existing)

        if settings.DEMO_MODE:
            entry = demo.load_fixture().get(digest)
            if entry is None:
                return Response({"error": "Demo mode: only the sample calls can be analysed. Use the sample calls on this page."},
                                status=status.HTTP_400_BAD_REQUEST)
            call = demo.create_demo_call(request.user, entry, filename=upload.name, file_size=upload.size)
            return Response(CallSerializer(call).data, status=status.HTTP_202_ACCEPTED)

        call = Call(
            agent=request.user,
            audio_file=upload,
            original_filename=upload.name[:255],
            file_size=upload.size,
            content_hash=digest,
            status=Call.Status.PENDING,
        )
        try:
            with transaction.atomic():
                call.save()  # الملف يُكتب على القرص داخل save() قبل الـ INSERT
                # الإرسال بعد الـ commit فقط: لا نرسل مهمة لسجل قد يُلغى.
                transaction.on_commit(lambda: enqueue_analysis(call.id))
        except IntegrityError:
            # طلبان متزامنان: الفحص أعلاه لم يرَ الأول، لكن القيد في قاعدة البيانات رآه.
            self._discard_file(call)
            return self._duplicate(Call.objects.get(agent=request.user, content_hash=digest))
        except Exception:
            self._discard_file(call)  # لا نترك ملفًا يتيمًا؛ وإن فشل هذا أيضًا فمهمة التنظيف الدورية تكفي
            raise

        return Response(CallSerializer(call).data, status=status.HTTP_202_ACCEPTED)

    @staticmethod
    def _find_existing(user, digest):
        return Call.objects.filter(agent=user, content_hash=digest).first()

    @staticmethod
    def _discard_file(call):
        name = call.audio_file.name
        if name:
            try:
                default_storage.delete(name)
            except Exception:
                log.warning("Could not delete orphan file %s", name)

    @staticmethod
    def _duplicate(existing):
        return Response(
            {"error": "This recording was already uploaded.", "call_id": existing.id},
            status=status.HTTP_409_CONFLICT,
        )


class CallListView(generics.ListAPIView):
    serializer_class = CallSerializer

    def get_queryset(self):
        qs = calls_visible_to(self.request.user)
        wanted = self.request.query_params.get("status")
        if wanted in Call.Status.values:
            qs = qs.filter(status=wanted)
        return qs


class CallDetailView(generics.RetrieveAPIView):
    serializer_class = CallDetailSerializer

    def get_queryset(self):
        # 404 (machi 403) l-appel dyal ghirek: ma n-3tiw-ch l-ma3loma beli kayn.
        return calls_visible_to(self.request.user)


class MyCallsView(generics.ListAPIView):
    """The caller's OWN calls (an agent's personal list), whatever their role."""
    serializer_class = CallSerializer

    def get_queryset(self):
        return Call.objects.filter(agent=self.request.user).select_related("agent")


class CallStatusView(generics.RetrieveAPIView):
    serializer_class = CallStatusSerializer

    def get_queryset(self):
        return calls_visible_to(self.request.user)


class QueueStatusView(APIView):
    """How busy the analysis queue is, counted over the calls THIS user may see (never other people's activity)."""

    def get(self, request):
        today = timezone.localdate()
        counts = calls_visible_to(request.user).aggregate(
            in_queue=Count("id", filter=Q(status=Call.Status.PENDING)),
            processing=Count("id", filter=Q(status=Call.Status.PROCESSING)),
            completed_today=Count("id", filter=Q(status=Call.Status.COMPLETED, finished_at__date=today)),
            failed_today=Count("id", filter=Q(status=Call.Status.FAILED, updated_at__date=today)),
        )
        return Response({"awaiting_import": 0, **counts})  # awaiting_import: reserved for the external call-centre import


class CallStatsView(APIView):
    """
    Headline numbers for the dashboards, computed by the DATABASE over the calls this user may see.
    The dashboards used to download every call just to count them; this is one small query instead.
    """

    def get(self, request):
        agg = calls_visible_to(request.user).aggregate(
            total_calls=Count("id"),
            analyzed_calls=Count("id", filter=Q(status=Call.Status.COMPLETED)),
            avg_duration=Avg("duration_sec"),
            avg_score=Avg(Cast(KT("results__stages__scoring__quality__score"), FloatField())),
        )
        return Response({
            "total_calls": agg["total_calls"],
            "analyzed_calls": agg["analyzed_calls"],
            "avg_duration": round(agg["avg_duration"]) if agg["avg_duration"] is not None else 0,
            "avg_score": round(agg["avg_score"]) if agg["avg_score"] is not None else None,  # None = nothing scored yet
        })
