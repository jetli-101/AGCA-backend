from django.contrib import admin
from .models import AgentInstance, AgentTask, AgentLog


@admin.register(AgentInstance)
class AgentInstanceAdmin(admin.ModelAdmin):
    list_display = ['name', 'agent_type', 'status', 'is_active', 'total_tasks', 'successful_tasks', 'created_at']
    list_filter = ['status', 'is_active', 'agent_type']
    search_fields = ['name', 'description']


@admin.register(AgentTask)
class AgentTaskAdmin(admin.ModelAdmin):
    list_display = ['title', 'agent', 'task_type', 'status', 'priority', 'created_at']
    list_filter = ['status', 'priority', 'task_type']
    search_fields = ['title', 'description']


@admin.register(AgentLog)
class AgentLogAdmin(admin.ModelAdmin):
    list_display = ['agent', 'level', 'message', 'created_at']
    list_filter = ['level']
