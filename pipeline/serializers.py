from rest_framework import serializers
from .models import PipelineStage, Deal, DealActivity


class PipelineStageSerializer(serializers.ModelSerializer):
    deal_count = serializers.SerializerMethodField()
    total_value = serializers.SerializerMethodField()

    class Meta:
        model = PipelineStage
        fields = [
            'id', 'name', 'text_id', 'order', 'probability', 'color',
            'description', 'is_active', 'is_won', 'is_lost',
            'deal_count', 'total_value',
            'created_at', 'updated_at',
        ]

    def get_deal_count(self, obj):
        return obj.deals.count()

    def get_total_value(self, obj):
        from django.db.models import Sum
        return float(obj.deals.aggregate(total=Sum('value'))['total'] or 0)


class DealActivitySerializer(serializers.ModelSerializer):
    performed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = DealActivity
        fields = [
            'id', 'deal', 'activity_type', 'title', 'description',
            'metadata', 'performed_by', 'performed_by_name', 'created_at',
        ]
        read_only_fields = ['id', 'performed_by', 'performed_by_name', 'created_at']

    def get_performed_by_name(self, obj):
        return obj.performed_by.full_name if obj.performed_by else 'System'


class DealListSerializer(serializers.ModelSerializer):
    stage_name = serializers.CharField(source='stage.name', read_only=True)
    stage_color = serializers.CharField(source='stage.color', read_only=True)
    lead_name = serializers.SerializerMethodField()
    company_name = serializers.SerializerMethodField()
    owner_name = serializers.SerializerMethodField()

    class Meta:
        model = Deal
        fields = [
            'id', 'title', 'description',
            'lead', 'lead_name', 'company', 'company_name',
            'stage', 'stage_name', 'stage_color',
            'value', 'currency', 'weighted_value',
            'priority', 'probability',
            'expected_close_date', 'actual_close_date',
            'owner', 'owner_name', 'source',
            'created_at', 'updated_at',
        ]

    def get_lead_name(self, obj):
        return obj.lead.full_name if obj.lead else None

    def get_company_name(self, obj):
        return obj.company.name if obj.company else None

    def get_owner_name(self, obj):
        return obj.owner.full_name if obj.owner else None


class DealDetailSerializer(serializers.ModelSerializer):
    stage_name = serializers.CharField(source='stage.name', read_only=True)
    stage_color = serializers.CharField(source='stage.color', read_only=True)
    lead_name = serializers.SerializerMethodField()
    company_name = serializers.SerializerMethodField()
    owner_name = serializers.SerializerMethodField()
    activities = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    updated_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Deal
        fields = [
            'id', 'title', 'description',
            'lead', 'lead_name', 'company', 'company_name',
            'stage', 'stage_name', 'stage_color',
            'value', 'currency', 'weighted_value',
            'priority', 'probability',
            'expected_close_date', 'actual_close_date', 'lost_reason',
            'owner', 'owner_name', 'source',
            'activities',
            'created_by', 'created_by_name', 'updated_by', 'updated_by_name',
            'created_at', 'updated_at',
        ]

    def get_lead_name(self, obj):
        return obj.lead.full_name if obj.lead else None

    def get_company_name(self, obj):
        return obj.company.name if obj.company else None

    def get_owner_name(self, obj):
        return obj.owner.full_name if obj.owner else None

    def get_created_by_name(self, obj):
        return obj.created_by.full_name if obj.created_by else None

    def get_updated_by_name(self, obj):
        return obj.updated_by.full_name if obj.updated_by else None

    def get_activities(self, obj):
        return DealActivitySerializer(obj.activities.all()[:20], many=True).data


class DealCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Deal
        fields = [
            'title', 'description',
            'lead', 'company', 'stage',
            'value', 'currency',
            'priority', 'probability',
            'expected_close_date', 'lost_reason',
            'owner', 'source',
        ]
