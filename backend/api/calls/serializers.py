from rest_framework import serializers

from .models import Call
from .validators import validate_audio_file


class CallUploadSerializer(serializers.Serializer):
    # Serializer d l-INPUT bohdo: l-client ykhdm ghir b l-fichier. Ma ykhdmch status/agent/hash.
    # (Mass-assignment: ila kan ModelSerializer b fields="__all__", l-user y9dr y7ett status="completed".)
    audio_file = serializers.FileField(validators=[validate_audio_file])


def _stages(call) -> dict:
    return (call.results or {}).get("stages") or {}


class CallSerializer(serializers.ModelSerializer):
    agent = serializers.StringRelatedField()
    agent_id = serializers.IntegerField(read_only=True)
    agent_name = serializers.SerializerMethodField()
    # Derived from `results` so the dashboard does not need to parse the raw JSON. None = not available (yet).
    sentiment = serializers.SerializerMethodField()
    score = serializers.SerializerMethodField()
    behavioral_score = serializers.SerializerMethodField()
    estimated_csat = serializers.SerializerMethodField()
    summary = serializers.SerializerMethodField()

    class Meta:
        model = Call
        # Whitelist ça7i7a: ma kan-exposiwch audio_file (path), content_hash...
        fields = ("id", "agent", "agent_id", "agent_name", "original_filename", "file_size", "status", "error_message", "duration_sec",
                  "created_at", "updated_at", "sentiment", "score", "behavioral_score", "estimated_csat", "summary")
        read_only_fields = fields

    def get_agent_name(self, obj):
        return f"{obj.agent.first_name} {obj.agent.last_name}".strip() or obj.agent.username

    def get_sentiment(self, obj):
        overall = ((_stages(obj).get("sentiment") or {}).get("summary") or {}).get("overall")
        return None if overall in (None, "unknown") else overall

    def get_score(self, obj):
        return ((_stages(obj).get("scoring") or {}).get("quality") or {}).get("score")

    def get_behavioral_score(self, obj):
        return ((_stages(obj).get("behavioral") or {}).get("analysis") or {}).get("behavioral_score")

    def get_estimated_csat(self, obj):
        return ((_stages(obj).get("scoring") or {}).get("csat") or {}).get("score")

    def get_summary(self, obj):
        return ((_stages(obj).get("llm") or {}).get("analysis") or {}).get("summary")


class CallDetailSerializer(CallSerializer):
    """التفاصيل الكاملة (النص + نتائج المراحل). القائمة تبقى خفيفة بلا results: قد يكبر الحقل كثيرًا."""

    class Meta(CallSerializer.Meta):
        fields = CallSerializer.Meta.fields + ("results",)
        read_only_fields = fields


class CallStatusSerializer(serializers.ModelSerializer):
    """Tiny payload for polling: the frontend asks every few seconds, so it must be cheap and reveal nothing else."""

    class Meta:
        model = Call
        fields = ("id", "status", "error_message", "updated_at")
        read_only_fields = fields
