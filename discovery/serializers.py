from rest_framework import serializers
from .models import DiscoveredBusiness, BuyingSignal, WebsiteAnalysis


class BuyingSignalSerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyingSignal
        fields = ['id', 'business', 'signal_type', 'confidence', 'description', 'source_url', 'detected_at']
        read_only_fields = ['id', 'detected_at']


class WebsiteAnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebsiteAnalysis
        fields = [
            'id', 'business', 'url', 'is_responsive', 'has_ssl', 'has_broken_links',
            'performance_score', 'design_quality', 'missing_features', 'findings', 'analysed_at',
        ]
        read_only_fields = ['id', 'analysed_at']


class DiscoveredBusinessListSerializer(serializers.ModelSerializer):
    signal_count = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = DiscoveredBusiness
        fields = [
            'id', 'name', 'website', 'industry', 'country', 'city', 'description',
            'status', 'business_size', 'has_website', 'website_quality',
            'has_ecommerce', 'has_booking', 'has_mobile_app', 'social_media_only',
            'discovery_source', 'opportunity_score', 'opportunity_summary',
            'technology_gaps', 'recommended_services',
            'contact_name', 'contact_email', 'contact_role',
            'discovered_by_agent', 'agent_name', 'signal_count',
            'created_by', 'created_by_name', 'created_at', 'updated_at',
        ]

    def get_signal_count(self, obj):
        return obj.buying_signals.count()

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name() if obj.created_by else None


class DiscoveredBusinessDetailSerializer(DiscoveredBusinessListSerializer):
    buying_signals = BuyingSignalSerializer(many=True, read_only=True)
    website_analysis = WebsiteAnalysisSerializer(read_only=True)

    class Meta(DiscoveredBusinessListSerializer.Meta):
        fields = DiscoveredBusinessListSerializer.Meta.fields + [
            'source_url', 'discovery_method', 'contact_phone',
            'company', 'buying_signals', 'website_analysis',
        ]


class DiscoveredBusinessCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiscoveredBusiness
        fields = [
            'name', 'website', 'industry', 'country', 'city', 'description',
            'status', 'business_size', 'has_website', 'website_quality',
            'has_ecommerce', 'has_booking', 'has_mobile_app', 'social_media_only',
            'discovery_source', 'source_url', 'discovery_method',
            'opportunity_score', 'opportunity_summary', 'technology_gaps', 'recommended_services',
            'contact_name', 'contact_email', 'contact_phone', 'contact_role',
        ]
