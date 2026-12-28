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

    @action(detail=False, methods=['get'])
    def stats(self, request):
        agents = AgentInstance.objects.all()
        total = agents.count()
        active = agents.filter(status='running').count()
        idle = agents.filter(status='idle').count()
        errored = agents.filter(status='error').count()
        disabled = agents.filter(status='disabled').count()

        total_tasks = AgentTask.objects.count()
        completed_tasks = AgentTask.objects.filter(status='completed').count()
        failed_tasks = AgentTask.objects.filter(status='failed').count()
        pending_tasks = AgentTask.objects.filter(status='pending').count()

        avg_response = agents.aggregate(avg=Avg('avg_response_time'))['avg'] or 0
        overall_success = 0
        if total_tasks > 0:
            overall_success = round((completed_tasks / total_tasks) * 100, 1)

        by_type = list(
            agents.values('agent_type__name')
            .annotate(count=Count('id'))
            .order_by('agent_type__name')
        )

        return Response({
            'total_agents': total,
            'active': active,
            'idle': idle,
            'errored': errored,
            'disabled': disabled,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'failed_tasks': failed_tasks,
            'pending_tasks': pending_tasks,
            'avg_response_time': round(avg_response, 2),
            'overall_success_rate': overall_success,
            'by_type': [{'type': t['agent_type__name'], 'count': t['count']} for t in by_type],
        })

    @action(detail=True, methods=['post'])
    def run_task(self, request, pk=None):
        agent = self.get_object()
        task_type = request.data.get('task_type', 'manual')
        title = request.data.get('title', f'Manual run: {agent.name}')
        input_data = request.data.get('input_data', {})

        task = AgentTask.objects.create(
            agent=agent,
            title=title,
            description=request.data.get('description', ''),
            task_type=task_type,
            priority=request.data.get('priority', 'medium'),
            input_data=input_data,
            created_by=request.user,
        )

        from .tasks import run_agent_task
        run_agent_task.delay(str(task.id))

        AuditLog.log(
            user=request.user, action_type='create', entity_name='AgentTask',
            entity_id=str(task.id), description=f'Triggered manual task for {agent.name}: {title}',
            request=request,
        )
        return Response(AgentTaskSerializer(task).data, status=status.HTTP_201_CREATED)


