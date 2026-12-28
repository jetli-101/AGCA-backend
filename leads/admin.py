from django.contrib import admin
from .models import Lead, LeadSource, LeadTag, LeadActivity, Company, Client


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ['name', 'industry', 'size', 'country', 'is_client', 'is_active', 'created_at']
    list_filter = ['is_client', 'is_active', 'industry', 'size']
    search_fields = ['name', 'industry', 'country']


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ['email', 'first_name', 'last_name', 'company_name', 'status', 'priority', 'score', 'created_at']
    list_filter = ['status', 'priority', 'source', 'industry']
    search_fields = ['email', 'first_name', 'last_name', 'company_name']


@admin.register(LeadSource)
class LeadSourceAdmin(admin.ModelAdmin):
    list_display = ['name', 'text_id', 'is_active']


@admin.register(LeadTag)
class LeadTagAdmin(admin.ModelAdmin):
    list_display = ['name', 'color']


@admin.register(LeadActivity)
class LeadActivityAdmin(admin.ModelAdmin):
    list_display = ['lead', 'activity_type', 'title', 'performed_by', 'created_at']
    list_filter = ['activity_type']


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['company', 'status', 'tier', 'contract_value', 'health_score', 'account_manager', 'created_at']
    list_filter = ['status', 'tier']
    search_fields = ['company__name', 'primary_contact_name', 'primary_contact_email']
