import logging
import os
from datetime import timedelta

from celery import shared_task
from celery.signals import worker_process_init
from celery.exceptions import SoftTimeLimitExceeded
from django.conf import settings
from django.utils import timezone

from ai.progress import ProgressTracker

from . import pipeline, services
from .models import Call

log = logging.getLogger(__name__)


def enqueue_analysis(call_id: int, countdown: int = 0) -> bool:
    """
    الإرسال إلى الطابور لا يُسقط الطلب أبدًا. إن كان Redis متوقفًا يبقى السجل pending
    وتلتقطه مهمة requeue_pending_calls لاحقًا. المستخدم لا يدفع ثمن عطل بنية تحتية.
    """
    try:
        analyze_call_task.apply_async(args=[call_id], countdown=countdown)
        return True
    except Exception:
        log.exception("Could not enqueue call %s; the sweeper will retry.", call_id)
        return False


@shared_task(bind=True, ignore_result=True)
def analyze_call_task(self, call_id: int):
    # 1) استحواذ ذرّي. نسخة مكررة من الرسالة (إعادة تسليم، أو sweeper) تنتهي هنا بلا ضرر.
    call = services.claim(call_id)
    if call is None:
        log.info("call %s already claimed or finished; skipping", call_id)
        return "skipped"

    # 2) سقف المحاولات: ملف يقتل العامل (نفاد الذاكرة...) لا يُعاد إلى الأبد.
    if call.attempts > settings.CALL_MAX_ATTEMPTS:
        services.fail(call_id, "Gave up after too many failed attempts.")
        return "poisoned"

    try:
        path = call.audio_file.path
        duration = pipeline.probe_audio(path)
        tracker = ProgressTracker(save=lambda snap: services.save_progress(call_id, snap))
        results = pipeline.analyze(path, duration, tracker)
        services.complete(call_id, duration, results)
        return "completed"

    except services.PermanentError as exc:
        services.fail(call_id, str(exc))
        return "failed"

    except services.TransientError as exc:
        if call.attempts >= settings.CALL_MAX_ATTEMPTS:
            services.fail(call_id, f"Temporary error persisted: {exc}")
            return "failed"
        services.release(call_id)
        enqueue_analysis(call_id, countdown=30 * 2 ** (call.attempts - 1))  # 30s, 60s, 120s...
        return "retry"

    except SoftTimeLimitExceeded:
        services.fail(call_id, "Analysis timed out.")
        return "failed"

    except Exception:
        # خطأ لم نتوقعه (ثغرة في الكود): نسجله كاملًا لنا، ونعطي المستخدم رسالة عامة. لا نعيد: غالبًا سيتكرر.
        log.exception("Unexpected error analysing call %s", call_id)
        services.fail(call_id, "Internal error during analysis.")
        return "failed"



@shared_task(ignore_result=True)
def recover_stuck_calls() -> int:
    """
    مالك واحد لحالة "عالق": هذه المهمة. إذا مات العامل (OOM مثلًا) يبقى processing.
    إعادة التسليم من Redis قد تصل أيضًا، لكن claim() يتجاهلها لأن الحالة ليست pending،
    فلا تتعارض الآليتان.
    """
    cutoff = timezone.now() - timedelta(minutes=settings.CALL_STUCK_AFTER_MINUTES)
    stuck = Call.objects.filter(status=Call.Status.PROCESSING, started_at__lt=cutoff)
    n = 0
    for call in stuck:
        if call.attempts >= settings.CALL_MAX_ATTEMPTS:
            services.fail(call.id, "Analysis kept crashing the worker; giving up.")
        elif services.release(call.id):
            enqueue_analysis(call.id)
        n += 1
    return n


@shared_task(ignore_result=True)
def requeue_pending_calls() -> int:
    """
    يعالج مشكلة الكتابة المزدوجة: سجل pending لم يصل إلى الطابور (توقف الخادم أو Redis).
    نلمس updated_at بعد الإرسال فلا يُعاد إرساله قبل مرور المدة مجددًا (نتفادى تضخم الطابور).
    النسخ المكررة لا تضر بفضل claim().
    """
    cutoff = timezone.now() - timedelta(minutes=settings.CALL_REQUEUE_AFTER_MINUTES)
    ids = list(Call.objects.filter(status=Call.Status.PENDING, updated_at__lt=cutoff).values_list("id", flat=True)[:500])
    for call_id in ids:
        if enqueue_analysis(call_id):
            Call.objects.filter(pk=call_id, status=Call.Status.PENDING).update(updated_at=timezone.now())
    return len(ids)


@shared_task(ignore_result=True)
def cleanup_orphan_files() -> int:
    """
    ملفات على القرص لا يشير إليها أي سجل (فشلت قاعدة البيانات بعد حفظ الملف، أو انقطعت العملية).
    نحذف فقط الأقدم من حدّ أدنى: ملف جديد قد يكون قيد الحفظ الآن (سباق مع رفع جارٍ).
    """
    root = os.path.join(settings.MEDIA_ROOT, "call_recordings")
    if not os.path.isdir(root):
        return 0
    cutoff = timezone.now().timestamp() - settings.ORPHAN_FILE_MIN_AGE_MINUTES * 60
    known = set(Call.objects.values_list("audio_file", flat=True))  # كافٍ للحجم الحالي؛ يُجزّأ عند التضخم
    removed = 0
    for dirpath, _dirs, files in os.walk(root):
        for fname in files:
            full = os.path.join(dirpath, fname)
            rel = os.path.relpath(full, settings.MEDIA_ROOT).replace(os.sep, "/")
            if rel in known:
                continue
            try:
                if os.path.getmtime(full) < cutoff:
                    os.remove(full)
                    removed += 1
            except OSError:
                log.warning("Could not remove orphan file %s", full)
    return removed


@worker_process_init.connect
def preload_models(**_):
    """
    تحميل النماذج عند إقلاع عملية العامل لا عند أول مكالمة: أول مستخدم لا يدفع ثمن التحميل (ثوانٍ إلى دقائق)،
    وأي خلل في الإعداد يظهر عند النشر لا بعد ساعة. يُفعَّل بـ PRELOAD_MODELS=1 (في Docker)، لا في الاختبارات.
    """
    if os.getenv("PRELOAD_MODELS") != "1" or settings.ANALYSIS_BACKEND != "full":
        return
    from ai import diarization, sentiment, transcription

    transcription._load(transcription.DEFAULT_MODEL)  # إلزامي: إن فشل يسقط العامل ويظهر العطل فورًا
    log.info("Whisper model preloaded")
    try:
        diarization._pipeline()
        log.info("Diarization pipeline preloaded")
    except Exception:
        # اختياري: يعمل العامل بنتائج جزئية. نسجل بوضوح بدل أن يختفي العطل داخل نتائج المكالمات وحدها.
        log.exception("Diarization could NOT be preloaded; calls will complete without speaker roles")
    try:
        sentiment._load()
        log.info("Sentiment model preloaded")
    except Exception:
        log.exception("Sentiment model could NOT be preloaded; calls will complete without sentiment")
