from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AgentInstanceViewSet, AgentTaskViewSet, AgentLogViewSet,
    trigger_ai_boss, trigger_cycle, system_health, voice_chat,
)

router = DefaultRouter()
router.register(r'instances', AgentInstanceViewSet, basename='agent-instance')
router.register(r'tasks', AgentTaskViewSet, basename='agent-task')
router.register(r'logs', AgentLogViewSet, basename='agent-log')

urlpatterns = [
    path('', include(router.urls)),
    path('ai-boss/trigger/', trigger_ai_boss, name='trigger-ai-boss'),
    path('cycles/<str:cycle_name>/trigger/', trigger_cycle, name='trigger-cycle'),
    path('health/', system_health, name='agent-system-health'),
    path('voice/chat/', voice_chat, name='voice-chat'),
]
