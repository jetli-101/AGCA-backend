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


class CampaignCreateUpdateSerializer(serializers.ModelSerializer):
    target_lead_ids = serializers.ListField(child=serializers.UUIDField(), required=False, write_only=True)

    class Meta:
        model = Campaign
        fields = [
            'name', 'description', 'campaign_type', 'status',
            'template', 'scheduled_at', 'target_lead_ids',
        ]

    def create(self, validated_data):
        lead_ids = validated_data.pop('target_lead_ids', [])
        campaign = Campaign.objects.create(**validated_data)
        if lead_ids:
            campaign.target_leads.set(lead_ids)
        return campaign

    def update(self, instance, validated_data):
        lead_ids = validated_data.pop('target_lead_ids', None)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()
        if lead_ids is not None:
            instance.target_leads.set(lead_ids)
        return instance


class OutreachMessageListSerializer(serializers.ModelSerializer):
    lead_name = serializers.SerializerMethodField()
    company_name = serializers.SerializerMethodField()
    campaign_name = serializers.CharField(source='campaign.name', read_only=True, default=None)
    sent_by_name = serializers.SerializerMethodField()

    class Meta:
        model = OutreachMessage
        fields = [
            'id', 'campaign', 'campaign_name',
            'lead', 'lead_name', 'company', 'company_name',
            'channel', 'status', 'subject', 'body',
            'recipient_email', 'recipient_name',
            'sent_at', 'opened_at', 'replied_at',
            'sent_by', 'sent_by_name', 'created_at', 'updated_at',
        ]

    def get_lead_name(self, obj):
        return obj.lead.full_name if obj.lead else None

    def get_company_name(self, obj):
        return obj.company.name if obj.company else None

    def get_sent_by_name(self, obj):
        return obj.sent_by.full_name if obj.sent_by else None


class OutreachMessageCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = OutreachMessage
        fields = [
            'campaign', 'lead', 'company',
            'channel', 'subject', 'body',
            'recipient_email', 'recipient_name',
        ]


class FollowUpSerializer(serializers.ModelSerializer):
    lead_name = serializers.SerializerMethodField()
    company_name = serializers.SerializerMethodField()
    assigned_to_name = serializers.SerializerMethodField()

    class Meta:
        model = FollowUp
        fields = [
            'id', 'lead', 'lead_name', 'company', 'company_name', 'message',
            'follow_up_type', 'status', 'subject', 'notes',
            'due_date', 'completed_at',
            'assigned_to', 'assigned_to_name',
            'created_by', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']

    def get_lead_name(self, obj):
        return obj.lead.full_name if obj.lead else None

    def get_company_name(self, obj):
        return obj.company.name if obj.company else None

    def get_assigned_to_name(self, obj):
        return obj.assigned_to.full_name if obj.assigned_to else None


class ProposalListSerializer(serializers.ModelSerializer):
    lead_name = serializers.SerializerMethodField()
    company_name = serializers.SerializerMethodField()
    client_name = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Proposal
        fields = [
            'id', 'title', 'lead', 'lead_name', 'company', 'company_name',
            'client', 'client_name', 'proposal_type', 'status', 'complexity',
            'estimated_value', 'currency', 'estimated_timeline',
            'generated_by_agent', 'sent_at', 'expires_at',
            'created_by', 'created_by_name', 'created_at', 'updated_at',
        ]

    def get_lead_name(self, obj):
        return obj.lead.full_name if obj.lead else None

    def get_company_name(self, obj):
        return obj.company.name if obj.company else None

    def get_client_name(self, obj):
        return obj.client.company.name if obj.client else None

    def get_created_by_name(self, obj):
        return obj.created_by.full_name if obj.created_by else None


class ProposalDetailSerializer(ProposalListSerializer):
    approved_by_name = serializers.SerializerMethodField()

    class Meta(ProposalListSerializer.Meta):
        fields = ProposalListSerializer.Meta.fields + [
            'client_background', 'business_problem', 'proposed_solution',
            'recommended_technology', 'functional_requirements', 'key_features',
            'implementation_phases', 'business_benefits', 'assumptions', 'notes',
            'accepted_at', 'rejected_at', 'approved_by', 'approved_by_name',
            'updated_by',
        ]

    def get_approved_by_name(self, obj):
        return obj.approved_by.full_name if obj.approved_by else None


class ProposalCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Proposal
        fields = [
            'title', 'lead', 'company', 'client', 'proposal_type', 'status',
            'client_background', 'business_problem', 'proposed_solution',
            'recommended_technology', 'functional_requirements', 'key_features',
            'implementation_phases', 'business_benefits', 'complexity',
            'estimated_timeline', 'estimated_value', 'currency',
            'assumptions', 'notes', 'expires_at',
        ]
