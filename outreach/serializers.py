from rest_framework import serializers
from .models import EmailTemplate, Campaign, OutreachMessage, FollowUp, Proposal


class EmailTemplateSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = EmailTemplate
        fields = [
            'id', 'name', 'subject', 'body', 'category', 'is_active',
            'created_by', 'created_by_name', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_by', 'created_by_name', 'created_at', 'updated_at']

    def get_created_by_name(self, obj):
        return obj.created_by.full_name if obj.created_by else None


class CampaignListSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    template_name = serializers.CharField(source='template.name', read_only=True, default=None)
    message_count = serializers.SerializerMethodField()
    lead_count = serializers.SerializerMethodField()

    class Meta:
        model = Campaign
        fields = [
            'id', 'name', 'description', 'campaign_type', 'status',
            'template', 'template_name', 'message_count', 'lead_count',
            'scheduled_at', 'started_at', 'completed_at',
            'created_by', 'created_by_name', 'created_at', 'updated_at',
        ]

    def get_created_by_name(self, obj):
        return obj.created_by.full_name if obj.created_by else None

    def get_message_count(self, obj):
        return obj.messages.count()

    def get_lead_count(self, obj):
        return obj.target_leads.count()


class CampaignDetailSerializer(CampaignListSerializer):
    target_lead_ids = serializers.SerializerMethodField()
    messages = serializers.SerializerMethodField()

    class Meta(CampaignListSerializer.Meta):
        fields = CampaignListSerializer.Meta.fields + ['target_lead_ids', 'messages']

    def get_target_lead_ids(self, obj):
        return [str(l.id) for l in obj.target_leads.all()]

    def get_messages(self, obj):
        return OutreachMessageListSerializer(obj.messages.all()[:50], many=True).data


