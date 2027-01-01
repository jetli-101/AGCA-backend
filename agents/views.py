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


class AgentTaskViewSet(viewsets.ModelViewSet):
    queryset = AgentTask.objects.select_related('agent', 'created_by')
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ('create',):
            return AgentTaskCreateSerializer
        return AgentTaskSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def get_queryset(self):
        qs = super().get_queryset()
        agent_id = self.request.query_params.get('agent')
        if agent_id:
            qs = qs.filter(agent_id=agent_id)
        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs

    @action(detail=True, methods=['post'])
    def execute(self, request, pk=None):
        task = self.get_object()
        if task.status not in ('pending', 'failed'):
            return Response(
                {'error': f'Cannot execute task in {task.status} status'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        from .tasks import run_agent_task
        run_agent_task.delay(str(task.id))
        return Response({'status': 'queued', 'task_id': str(task.id)})

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        task = self.get_object()
        if task.status in ('completed', 'cancelled'):
            return Response(
                {'error': f'Task already {task.status}'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        task.status = 'cancelled'
        task.save(update_fields=['status'])
        return Response(AgentTaskSerializer(task).data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        qs = AgentTask.objects.all()
        total = qs.count()
        completed = qs.filter(status='completed').count()
        failed = qs.filter(status='failed').count()
        pending = qs.filter(status='pending').count()
        in_progress = qs.filter(status='in_progress').count()

        avg_duration = qs.filter(
            duration_seconds__isnull=False,
        ).aggregate(avg=Avg('duration_seconds'))['avg'] or 0

        today_count = qs.filter(created_at__date=timezone.now().date()).count()

        recent = list(
            qs.order_by('-created_at')[:10].values(
                'id', 'title', 'status', 'task_type', 'duration_seconds', 'created_at',
                'agent__name',
            )
        )

        return Response({
            'total': total,
            'completed': completed,
            'failed': failed,
            'pending': pending,
            'in_progress': in_progress,
            'avg_duration': round(avg_duration, 2),
            'today_count': today_count,
            'success_rate': round((completed / total) * 100, 1) if total else 0,
            'recent': recent,
        })


class AgentLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AgentLog.objects.select_related('agent', 'task')
    serializer_class = AgentLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        agent_id = self.request.query_params.get('agent')
        if agent_id:
            qs = qs.filter(agent_id=agent_id)
        level = self.request.query_params.get('level')
        if level:
            qs = qs.filter(level=level)
        return qs


@api_view(['POST'])
@perm_classes([IsAuthenticated])
def voice_chat(request):
    """Process voice input text and return AI response."""
    from .services.ai_service import AIUnavailable, call_ollama
    text = request.data.get('text', '').strip()
    if not text:
        return Response({'error': 'No text provided'}, status=status.HTTP_400_BAD_REQUEST)

    system_prompt = (
        'You are the SmoothSurf AI Voice Assistant. You help the business owner manage their '
        'AI-powered client acquisition platform. You can provide status updates on agents, '
        'leads, discovery, and suggest actions. Keep responses conversational and under 3 sentences. '
        'You are speaking out loud so be natural and brief.'
    )

    # Context-aware responses for common queries
    text_lower = text.lower()
    if any(w in text_lower for w in ['status', 'how are', 'what is happening', 'update']):
        from .models import AgentInstance, AgentTask
        agents = AgentInstance.objects.filter(is_active=True)
        running = agents.filter(status='running').count()
        total = agents.count()
        tasks_today = AgentTask.objects.filter(created_at__date=timezone.now().date()).count()
        completed = AgentTask.objects.filter(status='completed', created_at__date=timezone.now().date()).count()

        from leads.models import Lead
        total_leads = Lead.objects.count()
        new_leads = Lead.objects.filter(status='new').count()

        context = (
            f'Current status: {running} of {total} agents are running. '
            f'{tasks_today} tasks today, {completed} completed. '
            f'{total_leads} total leads, {new_leads} new and unprocessed.'
        )
        prompt = f'{context}\n\nUser asked: {text}'
    elif any(w in text_lower for w in ['run', 'start', 'launch', 'trigger', 'begin']):
        from .tasks import ai_boss_orchestrate
        ai_boss_orchestrate.delay()
        return Response({
            'response': 'Done. I have triggered the AI Boss to orchestrate all agents. '
                        'They will start discovering businesses, analysing websites, and qualifying leads now.',
            'action': 'ai_boss_triggered',
        })
    elif any(w in text_lower for w in ['discover', 'find', 'search', 'business']):
        from .tasks import run_discovery_cycle
        run_discovery_cycle.delay()
        return Response({
            'response': 'I have launched a discovery cycle. The agents are now searching for new businesses '
                        'in our target markets. Results will appear in the Discovery section shortly.',
            'action': 'discovery_triggered',
        })
    else:
        prompt = text

    try:
        response_text = call_ollama(prompt, system_prompt)
    except AIUnavailable as e:
        return Response({'response': str(e)})
    return Response({'response': response_text})


@api_view(['POST'])
@perm_classes([IsAuthenticated])
def trigger_ai_boss(request):
    from .tasks import ai_boss_orchestrate
    ai_boss_orchestrate.delay()
    AuditLog.log(
        user=request.user, action_type='create', entity_name='AIBoss',
        entity_id='orchestrate', description='Manually triggered AI Boss orchestration',
        request=request,
    )
    return Response({'status': 'queued', 'message': 'AI Boss orchestration triggered'})


@api_view(['POST'])
@perm_classes([IsAuthenticated])
def trigger_cycle(request, cycle_name):
    from . import tasks as agent_tasks

    cycle_map = {
        'discovery': agent_tasks.run_discovery_cycle,
        'analysis': agent_tasks.run_website_analysis_cycle,
        'signals': agent_tasks.run_signal_detection_cycle,
        'qualification': agent_tasks.run_lead_qualification_cycle,
        'followups': agent_tasks.run_followup_cycle,
    }

    task_func = cycle_map.get(cycle_name)
    if not task_func:
        return Response(
            {'error': f'Unknown cycle: {cycle_name}', 'available': list(cycle_map.keys())},
            status=status.HTTP_400_BAD_REQUEST,
        )

    task_func.delay()
    AuditLog.log(
        user=request.user, action_type='create', entity_name='AgentCycle',
        entity_id=cycle_name, description=f'Manually triggered {cycle_name} cycle',
        request=request,
    )
    return Response({'status': 'queued', 'cycle': cycle_name})


@api_view(['GET'])
@perm_classes([IsAuthenticated])
def system_health(request):
    agents = AgentInstance.objects.all()
    total = agents.count()
    running = agents.filter(status='running').count()
    errored = agents.filter(status='error').count()
    idle = agents.filter(status='idle').count()

    pending_tasks = AgentTask.objects.filter(status='pending').count()
    in_progress_tasks = AgentTask.objects.filter(status='in_progress').count()

    recent_errors = list(
        AgentLog.objects.filter(level='error')
        .order_by('-created_at')[:5]
        .values('agent__name', 'message', 'created_at')
    )

    ollama_ok = check_ollama_available()

    return Response({
        'agents': {
            'total': total,
            'running': running,
            'idle': idle,
            'errored': errored,
        },
        'tasks': {
            'pending': pending_tasks,
            'in_progress': in_progress_tasks,
        },
        'services': {
            'ollama': ollama_ok,
            'redis': True,
        },
        'recent_errors': recent_errors,
    })
