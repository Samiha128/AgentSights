"""
Validation dyal l-audio. Kol upload = input mn l-7arij => ma n-tqo f walo.

Kayn 4 tbaqat, mn arkhs l-aghla (n-rfdo bkri):
  1. Taille       -> rkhisa (metadata)
  2. Extension    -> rkhisa, walakin l-user y9dr ybdlha
  3. Magic bytes  -> kaysmaH ghir b 16 bytes mn l-bdya, kaykshef "virus.exe msmmi a.wav"
  4. Décodage réel (ffprobe) -> a9wa, walakin ghali; kaytdar f l-worker (Phase 3)
Hna kan-dirou 1-3. L-4 kay-tdar dakhl l-pipeline, w ila ffl l-call kat-wlli `failed`.
"""
import hashlib

from django.conf import settings
from django.core.exceptions import ValidationError

# extension -> fonction katchoof wach l-header s7i7
ALLOWED_EXTENSIONS = (".wav", ".mp3", ".m4a", ".ogg", ".flac")


def _is_wav(h: bytes) -> bool:
    return h[:4] == b"RIFF" and h[8:12] == b"WAVE"


def _is_mp3(h: bytes) -> bool:
    # ID3 tag, wla frame sync (11 bits = 1)
    return h[:3] == b"ID3" or (len(h) >= 2 and h[0] == 0xFF and (h[1] & 0xE0) == 0xE0)


def _is_m4a(h: bytes) -> bool:
    return h[4:8] == b"ftyp"


def _is_ogg(h: bytes) -> bool:
    return h[:4] == b"OggS"


def _is_flac(h: bytes) -> bool:
    return h[:4] == b"fLaC"


_SIGNATURES = {
    ".wav": _is_wav,
    ".mp3": _is_mp3,
    ".m4a": _is_m4a,
    ".ogg": _is_ogg,
    ".flac": _is_flac,
}


def validate_audio_file(upload) -> None:
    """Kayrf3 ValidationError b message wadih l-user. Ma kaybdl-ch l-fichier."""
    # 1) taille
    max_bytes = settings.MAX_AUDIO_UPLOAD_BYTES
    if upload.size == 0:
        raise ValidationError("The file is empty.")
    if upload.size > max_bytes:
        raise ValidationError(f"File too large. Maximum size is {max_bytes // (1024 * 1024)} MB.")

    # 2) extension
    name = (upload.name or "").lower()
    ext = next((e for e in ALLOWED_EXTENSIONS if name.endswith(e)), None)
    if ext is None:
        raise ValidationError(f"Unsupported file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}.")

    # 3) contenu réel
    pos = upload.tell()
    upload.seek(0)
    header = upload.read(16)
    upload.seek(pos)
    if not _SIGNATURES[ext](header):
        raise ValidationError("The file content does not match its extension.")


def sha256_of(upload) -> str:
    """Hash b chunks (ma kay-7mlch l-fichier kamel f RAM) w kay-rj3 l-pointer l-bdya."""
    h = hashlib.sha256()
    upload.seek(0)
    for chunk in upload.chunks():
        h.update(chunk)
    upload.seek(0)
    return h.hexdigest()
