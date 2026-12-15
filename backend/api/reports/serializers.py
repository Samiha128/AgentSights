from rest_framework import serializers

from .models import Report


def _mmss(seconds: int) -> str:
    return f"{seconds // 60}:{seconds % 60:02d}"


class ReportSerializer(serializers.ModelSerializer):
    """
    Flat shape that matches the frontend's DemoAgentReport / DemoTeamReport, so the screens connect without translation.
    """
    agent_id = serializers.IntegerField(read_only=True)
    agentName = serializers.SerializerMethodField()
    agentEmail = serializers.EmailField(source="agent.email", read_only=True)
    period = serializers.CharField(source="data.period", read_only=True)
    date = serializers.SerializerMethodField()
    overallScore = serializers.SerializerMethodField()
    avgCallDuration = serializers.SerializerMethodField()

    class Meta:
        model = Report
        fields = ("id", "agent_id", "agentName", "agentEmail", "type", "period", "period_start", "period_end", "date", "overallScore", "avgCallDuration")
        read_only_fields = fields

    def get_agentName(self, obj):
        return f"{obj.agent.first_name} {obj.agent.last_name}".strip() or obj.agent.username

    def get_date(self, obj):
        return obj.created_at.date().isoformat()

    def get_overallScore(self, obj):
        return obj.data.get("score")

    def get_avgCallDuration(self, obj):
        return _mmss(obj.data.get("avgDuration", 0))

    def to_representation(self, obj):
        out = super().to_representation(obj)
        # The numbers and texts of the report itself (score, trend, strengths, topSkills, executiveSummary...).
        out.update({k: v for k, v in obj.data.items() if k not in out})
        return out


class ReportListSerializer(ReportSerializer):
    """Cards in a list only need the headline numbers: do not ship every text of every report."""

    LIGHT = ("score", "trend", "totalCalls", "avgDuration", "rating", "summary", "aiGenerated", "csatScore")

    def to_representation(self, obj):
        out = serializers.ModelSerializer.to_representation(self, obj)
        out.update({k: obj.data.get(k) for k in self.LIGHT})
        return out


class GenerateReportSerializer(serializers.Serializer):
    agent_id = serializers.IntegerField(required=False)
    report_type = serializers.ChoiceField(choices=("week", "month", "weekly", "monthly"))
    start_date = serializers.DateField(required=False, allow_null=True)
    end_date = serializers.DateField(required=False, allow_null=True)

    def validate_report_type(self, value):
        return {"week": "weekly", "month": "monthly"}.get(value, value)  # the frontend sends week/month
