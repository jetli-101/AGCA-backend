from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes as perm_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Avg, Sum, Q
from django.utils import timezone

from .models import AgentInstance, AgentTask, AgentLog
from .serializers import (
    AgentInstanceListSerializer, AgentInstanceDetailSerializer, AgentInstanceCreateUpdateSerializer,
    AgentTaskSerializer, AgentTaskCreateSerializer, AgentLogSerializer,
)
from accounts.models import AuditLog
from .services.ai_service import check_ollama_available


class AgentInstanceViewSet(viewsets.ModelViewSet):
    queryset = AgentInstance.objects.select_related('agent_type', 'created_by', 'updated_by')
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return AgentInstanceCreateUpdateSerializer
        if self.action == 'retrieve':
            return AgentInstanceDetailSerializer
        return AgentInstanceListSerializer

    def perform_create(self, serializer):
        agent = serializer.save(created_by=self.request.user, updated_by=self.request.user)
        AuditLog.log(
            user=self.request.user, action_type='create', entity_name='AgentInstance',
            entity_id=str(agent.id), description=f'Created agent: {agent.name}',
            request=self.request,
        )

    def perform_update(self, serializer):
        agent = serializer.save(updated_by=self.request.user)
        AuditLog.log(
            user=self.request.user, action_type='update', entity_name='AgentInstance',
            entity_id=str(agent.id), description=f'Updated agent: {agent.name}',
            request=self.request,
        )

    def perform_destroy(self, instance):
        AuditLog.log(
            user=self.request.user, action_type='delete', entity_name='AgentInstance',
            entity_id=str(instance.id), description=f'Deleted agent: {instance.name}',
            request=self.request,
        )
        instance.delete()

    @action(detail=True, methods=['post'])
    def toggle_status(self, request, pk=None):
        agent = self.get_object()
        if agent.status == 'disabled':
            agent.status = 'idle'
        elif agent.status in ('idle', 'paused', 'error'):
            agent.status = 'running'
        elif agent.status == 'running':
            agent.status = 'paused'
        agent.save()
        AuditLog.log(
            user=request.user, action_type='update', entity_name='AgentInstance',
            entity_id=str(agent.id), description=f'Toggled agent status to {agent.status}: {agent.name}',
            request=request,
        )
        return Response(AgentInstanceListSerializer(agent).data)

    @action(detail=True, methods=['post'])
    def disable(self, request, pk=None):
        agent = self.get_object()
        agent.status = 'disabled'
        agent.is_active = False
        agent.save()
        return Response(AgentInstanceListSerializer(agent).data)

