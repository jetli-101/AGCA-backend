from rest_framework import serializers
from .models import Lead, LeadSource, LeadTag, LeadActivity, Company, Client


class CompanyListSerializer(serializers.ModelSerializer):
    lead_count = serializers.SerializerMethodField()
    total_value = serializers.SerializerMethodField()

    class Meta:
        model = Company
        fields = [
            'id', 'name', 'website', 'industry', 'size', 'phone', 'email',
            'city', 'country', 'annual_revenue', 'currency',
            'is_active', 'is_client', 'lead_count', 'total_value',
            'created_at', 'updated_at',
        ]

    def get_lead_count(self, obj):
        return obj.leads.count()

    def get_total_value(self, obj):
        from django.db.models import Sum
        return float(obj.leads.aggregate(total=Sum('estimated_value'))['total'] or 0)


class CompanyDetailSerializer(serializers.ModelSerializer):
    lead_count = serializers.SerializerMethodField()
    total_value = serializers.SerializerMethodField()
    leads = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    updated_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Company
        fields = [
            'id', 'name', 'website', 'industry', 'size', 'description',
            'logo_url', 'linkedin_url', 'phone', 'email',
            'address', 'city', 'state', 'country',
            'annual_revenue', 'currency', 'founded_year', 'technologies',
            'is_active', 'is_client',
            'lead_count', 'total_value', 'leads',
            'created_by', 'created_by_name', 'updated_by', 'updated_by_name',
            'created_at', 'updated_at',
        ]

    def get_lead_count(self, obj):
        return obj.leads.count()

    def get_total_value(self, obj):
        from django.db.models import Sum
        return float(obj.leads.aggregate(total=Sum('estimated_value'))['total'] or 0)

    def get_leads(self, obj):
        return [
            {
                'id': str(l.id),
                'full_name': l.full_name,
                'email': l.email,
                'job_title': l.job_title,
                'status': l.status,
                'priority': l.priority,
                'score': l.score,
                'estimated_value': float(l.estimated_value),
            }
            for l in obj.leads.all()[:20]
        ]

    def get_created_by_name(self, obj):
        return obj.created_by.full_name if obj.created_by else None

    def get_updated_by_name(self, obj):
        return obj.updated_by.full_name if obj.updated_by else None


class CompanyCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = [
            'name', 'website', 'industry', 'size', 'description',
            'logo_url', 'linkedin_url', 'phone', 'email',
            'address', 'city', 'state', 'country',
            'annual_revenue', 'currency', 'founded_year', 'technologies',
            'is_active', 'is_client',
        ]


class LeadSourceSerializer(serializers.ModelSerializer):
    lead_count = serializers.SerializerMethodField()

    class Meta:
        model = LeadSource
        fields = ['id', 'name', 'text_id', 'description', 'is_active', 'lead_count', 'created_at', 'updated_at']

    def get_lead_count(self, obj):
        return obj.leads.count()


class LeadTagSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeadTag
        fields = ['id', 'name', 'color', 'created_at']


class LeadActivitySerializer(serializers.ModelSerializer):
    performed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = LeadActivity
        fields = ['id', 'lead', 'activity_type', 'title', 'description', 'metadata', 'performed_by', 'performed_by_name', 'created_at']
        read_only_fields = ['id', 'performed_by', 'performed_by_name', 'created_at']

    def get_performed_by_name(self, obj):
        if obj.performed_by:
            return obj.performed_by.full_name
        return 'System'


class LeadListSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    source_name = serializers.CharField(source='source.name', read_only=True, default=None)
    assigned_to_name = serializers.SerializerMethodField()
    company_obj = serializers.SerializerMethodField()
    tags = LeadTagSerializer(many=True, read_only=True)

    class Meta:
        model = Lead
        fields = [
            'id', 'first_name', 'last_name', 'full_name', 'email', 'phone',
            'company', 'company_name', 'company_obj', 'job_title', 'industry', 'country', 'city',
            'status', 'priority', 'score', 'source', 'source_name',
            'assigned_to', 'assigned_to_name', 'tags',
            'estimated_value', 'currency',
            'last_contacted_at', 'next_follow_up',
            'created_at', 'updated_at',
        ]

    def get_assigned_to_name(self, obj):
        if obj.assigned_to:
            return obj.assigned_to.full_name
        return None

    def get_company_obj(self, obj):
        if obj.company:
            return {'id': str(obj.company.id), 'name': obj.company.name}
        return None


class LeadDetailSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    source_name = serializers.CharField(source='source.name', read_only=True, default=None)
    assigned_to_name = serializers.SerializerMethodField()
    company_obj = serializers.SerializerMethodField()
    tags = LeadTagSerializer(many=True, read_only=True)
    activities = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    updated_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Lead
        fields = [
            'id', 'first_name', 'last_name', 'full_name', 'email', 'phone',
            'job_title', 'linkedin_url',
            'company', 'company_name', 'company_obj', 'company_website', 'company_size', 'industry', 'country', 'city',
            'status', 'priority', 'score', 'source', 'source_name',
            'assigned_to', 'assigned_to_name', 'tags',
            'estimated_value', 'currency', 'converted_at', 'lost_reason',
            'notes', 'last_contacted_at', 'next_follow_up',
            'activities',
            'created_by', 'created_by_name', 'updated_by', 'updated_by_name',
            'created_at', 'updated_at',
        ]

    def get_assigned_to_name(self, obj):
        if obj.assigned_to:
            return obj.assigned_to.full_name
        return None

    def get_company_obj(self, obj):
        if obj.company:
            return {'id': str(obj.company.id), 'name': obj.company.name}
        return None

    def get_created_by_name(self, obj):
        if obj.created_by:
            return obj.created_by.full_name
        return None

    def get_updated_by_name(self, obj):
        if obj.updated_by:
            return obj.updated_by.full_name
        return None

    def get_activities(self, obj):
        return LeadActivitySerializer(obj.activities.all()[:20], many=True).data


class LeadCreateSerializer(serializers.ModelSerializer):
    tag_ids = serializers.ListField(child=serializers.UUIDField(), required=False, write_only=True)

    class Meta:
        model = Lead
        fields = [
            'first_name', 'last_name', 'email', 'phone', 'job_title', 'linkedin_url',
            'company', 'company_name', 'company_website', 'company_size', 'industry', 'country', 'city',
            'status', 'priority', 'score', 'source', 'assigned_to',
            'estimated_value', 'currency', 'notes',
            'next_follow_up', 'tag_ids',
        ]

    def create(self, validated_data):
        tag_ids = validated_data.pop('tag_ids', [])
        lead = Lead.objects.create(**validated_data)
        if tag_ids:
            lead.tags.set(tag_ids)
        return lead


class LeadUpdateSerializer(serializers.ModelSerializer):
    tag_ids = serializers.ListField(child=serializers.UUIDField(), required=False, write_only=True)

    class Meta:
        model = Lead
        fields = [
            'first_name', 'last_name', 'email', 'phone', 'job_title', 'linkedin_url',
            'company', 'company_name', 'company_website', 'company_size', 'industry', 'country', 'city',
            'status', 'priority', 'score', 'source', 'assigned_to',
            'estimated_value', 'currency', 'notes', 'lost_reason',
            'next_follow_up', 'tag_ids',
        ]

    def update(self, instance, validated_data):
        tag_ids = validated_data.pop('tag_ids', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if tag_ids is not None:
            instance.tags.set(tag_ids)
        return instance


class ClientListSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='company.name', read_only=True)
    company_industry = serializers.CharField(source='company.industry', read_only=True)
    company_country = serializers.CharField(source='company.country', read_only=True)
    account_manager_name = serializers.SerializerMethodField()
    lead_count = serializers.SerializerMethodField()

    class Meta:
        model = Client
        fields = [
            'id', 'company', 'company_name', 'company_industry', 'company_country',
            'status', 'tier', 'contract_value', 'currency',
            'contract_start', 'contract_end', 'billing_cycle',
            'primary_contact_name', 'primary_contact_email',
            'health_score', 'last_interaction',
            'account_manager', 'account_manager_name', 'lead_count',
            'created_at', 'updated_at',
        ]

    def get_account_manager_name(self, obj):
        return obj.account_manager.full_name if obj.account_manager else None

    def get_lead_count(self, obj):
        return obj.company.leads.count()


class ClientDetailSerializer(ClientListSerializer):
    company_detail = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    deals = serializers.SerializerMethodField()

    class Meta(ClientListSerializer.Meta):
        fields = ClientListSerializer.Meta.fields + [
            'primary_contact_phone', 'notes',
            'company_detail', 'created_by', 'created_by_name', 'deals',
        ]

    def get_company_detail(self, obj):
        return {
            'id': str(obj.company.id),
            'name': obj.company.name,
            'website': obj.company.website,
            'industry': obj.company.industry,
            'size': obj.company.size,
            'phone': obj.company.phone,
            'email': obj.company.email,
            'city': obj.company.city,
            'country': obj.company.country,
            'annual_revenue': float(obj.company.annual_revenue) if obj.company.annual_revenue else None,
        }

    def get_created_by_name(self, obj):
        return obj.created_by.full_name if obj.created_by else None

    def get_deals(self, obj):
        from pipeline.models import Deal
        deals = Deal.objects.filter(company=obj.company).select_related('stage')[:10]
        return [
            {
                'id': str(d.id), 'title': d.title, 'value': float(d.value),
                'currency': d.currency, 'stage_name': d.stage.name,
            }
            for d in deals
        ]


class ClientCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = [
            'company', 'status', 'tier',
            'contract_value', 'currency', 'contract_start', 'contract_end', 'billing_cycle',
            'primary_contact_name', 'primary_contact_email', 'primary_contact_phone',
            'health_score', 'notes', 'account_manager',
        ]
