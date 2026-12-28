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


