from rest_framework import serializers

from .models import Call
from .validators import validate_audio_file


class CallUploadSerializer(serializers.Serializer):
    # Serializer d l-INPUT bohdo: l-client ykhdm ghir b l-fichier. Ma ykhdmch status/agent/hash.
    # (Mass-assignment: ila kan ModelSerializer b fields="__all__", l-user y9dr y7ett status="completed".)
    audio_file = serializers.FileField(validators=[validate_audio_file])


class CallSerializer(serializers.ModelSerializer):
    agent = serializers.StringRelatedField()

    class Meta:
        model = Call
        # Whitelist ça7i7a: ma kan-exposiwch audio_file (path), content_hash...
        fields = ("id", "agent", "original_filename", "file_size", "status", "error_message", "duration_sec", "created_at", "updated_at")
        read_only_fields = fields


class CallDetailSerializer(CallSerializer):
    """التفاصيل الكاملة (النص + نتائج المراحل). القائمة تبقى خفيفة بلا results: قد يكبر الحقل كثيرًا."""

    class Meta(CallSerializer.Meta):
        fields = CallSerializer.Meta.fields + ("results",)
        read_only_fields = fields
