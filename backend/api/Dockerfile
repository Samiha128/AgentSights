FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

# ffmpeg يوفّر ffprobe الذي يتحقق منه العامل من أن الملف صوت حقيقي.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
# نسخ requirements أولًا: الطبقة تُخزَّن مؤقتًا ولا تُعاد ما دامت التبعيات لم تتغير.
COPY requirements.txt requirements-prod.txt requirements-ai.txt ./
# torch بنسخة CPU (~200MB) بدل نسخة CUDA الافتراضية على Linux (جيجابايتات لن نستعملها بلا GPU).
RUN pip install --no-cache-dir torch==2.5.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cpu     && pip install --no-cache-dir -r requirements-prod.txt -r requirements-ai.txt

COPY . .

# لا نشغّل العملية بصلاحيات root.
# /models: ذاكرة النماذج المؤقتة (HuggingFace). مجلد بملكية app كي يرث الـ volume المسمّى الصلاحيات الصحيحة.
# /celerybeat: where Celery Beat keeps its schedule file. /app belongs to root (COPY above), so the non-root user
# cannot create files there; this folder belongs to `app`, and a named volume mounted on it inherits that ownership.
ENV HF_HOME=/models
RUN useradd --create-home app && mkdir -p /app/media /models /celerybeat && chown -R app:app /app/media /models /celerybeat
USER app

EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
