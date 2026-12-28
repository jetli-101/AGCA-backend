from django.contrib import admin
from .models import PipelineStage, Deal, DealActivity


@admin.register(PipelineStage)
class PipelineStageAdmin(admin.ModelAdmin):
    list_display = ('name', 'text_id', 'order', 'probability', 'is_active', 'is_won', 'is_lost')
    ordering = ('order',)


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    list_display = ('title', 'stage', 'value', 'currency', 'priority', 'owner', 'expected_close_date', 'created_at')
    list_filter = ('stage', 'priority', 'currency')
    search_fields = ('title', 'description')


@admin.register(DealActivity)
class DealActivityAdmin(admin.ModelAdmin):
    list_display = ('deal', 'activity_type', 'title', 'performed_by', 'created_at')
    list_filter = ('activity_type',)
