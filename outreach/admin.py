from django.contrib import admin
from .models import EmailTemplate, Campaign, OutreachMessage, FollowUp, Proposal


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject', 'category', 'is_active', 'created_at')


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ('name', 'campaign_type', 'status', 'created_by', 'created_at')
    list_filter = ('campaign_type', 'status')


@admin.register(OutreachMessage)
class OutreachMessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'channel', 'status', 'recipient_name', 'sent_at', 'created_at')
    list_filter = ('channel', 'status')


@admin.register(FollowUp)
class FollowUpAdmin(admin.ModelAdmin):
    list_display = ('subject', 'follow_up_type', 'status', 'due_date', 'assigned_to', 'created_at')
    list_filter = ('follow_up_type', 'status')


@admin.register(Proposal)
class ProposalAdmin(admin.ModelAdmin):
    list_display = ('title', 'proposal_type', 'status', 'complexity', 'estimated_value', 'created_at')
    list_filter = ('proposal_type', 'status', 'complexity')
