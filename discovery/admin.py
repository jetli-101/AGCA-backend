from django.contrib import admin
from .models import DiscoveredBusiness, BuyingSignal, WebsiteAnalysis


@admin.register(DiscoveredBusiness)
class DiscoveredBusinessAdmin(admin.ModelAdmin):
    list_display = ['name', 'industry', 'country', 'status', 'opportunity_score', 'has_website', 'created_at']
    list_filter = ['status', 'country', 'industry', 'has_website', 'discovered_by_agent']
    search_fields = ['name', 'industry', 'country', 'city']


@admin.register(BuyingSignal)
class BuyingSignalAdmin(admin.ModelAdmin):
    list_display = ['business', 'signal_type', 'confidence', 'detected_at']
    list_filter = ['signal_type', 'confidence']


@admin.register(WebsiteAnalysis)
class WebsiteAnalysisAdmin(admin.ModelAdmin):
    list_display = ['business', 'url', 'is_responsive', 'has_ssl', 'performance_score', 'design_quality']
    list_filter = ['is_responsive', 'has_ssl', 'design_quality']
