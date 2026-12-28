import logging
from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)

# Import runners to register them
import agents.services.runners  # noqa: F401
from agents.services.engine import execute_task


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def run_agent_task(self, task_id: str):
    from agents.models import AgentTask
    try:
        task = AgentTask.objects.select_related('agent', 'agent__agent_type').get(id=task_id)
    except AgentTask.DoesNotExist:
        logger.error(f'Task {task_id} not found')
        return {'error': 'Task not found'}

    try:
        result = execute_task(task)
        return {'status': 'completed', 'task_id': task_id, 'result': str(result)[:500]}
    except Exception as e:
        logger.error(f'Task {task_id} failed: {e}')
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e)
        return {'status': 'failed', 'task_id': task_id, 'error': str(e)[:200]}


@shared_task
def run_discovery_cycle():
    """AI Boss scheduled task: run discovery across target markets."""
    from agents.models import AgentInstance, AgentTask
    from accounts.models import AgentType

    scout = AgentInstance.objects.filter(
        agent_type__name__icontains='discovery',
        is_active=True,
    ).first()

    if not scout:
        logger.info('No active Discovery Scout agent found')
        return {'skipped': True, 'reason': 'No active discovery agent'}

    markets = [
        {'industry': 'Hotels & Hospitality', 'country': 'Uganda'},
        {'industry': 'Healthcare', 'country': 'Kenya'},
        {'industry': 'Real Estate', 'country': 'United Kingdom'},
        {'industry': 'Restaurants & Food', 'country': 'United Arab Emirates'},
        {'industry': 'Education & Training', 'country': 'Nigeria'},
        {'industry': 'Retail & E-commerce', 'country': 'South Africa'},
    ]

    import random
    market = random.choice(markets)

    task = AgentTask.objects.create(
        agent=scout,
        title=f'Discover {market["industry"]} in {market["country"]}',
        description=f'Automated discovery of {market["industry"]} businesses in {market["country"]}',
        task_type='discovery',
        priority='medium',
        input_data=market,
    )

    run_agent_task.delay(str(task.id))
    return {'task_id': str(task.id), 'market': market}


@shared_task
def run_website_analysis_cycle():
    """AI Boss scheduled task: analyse websites of discovered businesses."""
    from agents.models import AgentInstance, AgentTask

    analyst = AgentInstance.objects.filter(
        agent_type__name__icontains='website intelligence',
        is_active=True,
    ).first()

    if not analyst:
        return {'skipped': True}

    task = AgentTask.objects.create(
        agent=analyst,
        title='Batch Website Analysis',
        description='Analyse websites of recently discovered businesses',
        task_type='analysis',
        priority='medium',
    )

    run_agent_task.delay(str(task.id))
    return {'task_id': str(task.id)}


@shared_task
def run_signal_detection_cycle():
    """AI Boss scheduled task: detect buying signals."""
    from agents.models import AgentInstance, AgentTask

    detector = AgentInstance.objects.filter(
        agent_type__name__icontains='signal',
        is_active=True,
    ).first()

    if not detector:
        return {'skipped': True}

    task = AgentTask.objects.create(
        agent=detector,
        title='Buying Signal Detection',
        description='Scan businesses for buying intent signals',
        task_type='signal_detection',
        priority='medium',
    )

    run_agent_task.delay(str(task.id))
    return {'task_id': str(task.id)}


@shared_task
def run_lead_qualification_cycle():
    """AI Boss scheduled task: score and qualify new leads."""
    from agents.models import AgentInstance, AgentTask

    qualifier = AgentInstance.objects.filter(
        agent_type__name__icontains='qualifier',
        is_active=True,
    ).first()

    if not qualifier:
        return {'skipped': True}

    task = AgentTask.objects.create(
        agent=qualifier,
        title='Lead Qualification Batch',
        description='Score and qualify unscored leads',
        task_type='qualification',
        priority='high',
    )

    run_agent_task.delay(str(task.id))
    return {'task_id': str(task.id)}


@shared_task
def run_followup_cycle():
    """AI Boss scheduled task: manage overdue follow-ups."""
    from agents.models import AgentInstance, AgentTask

    manager = AgentInstance.objects.filter(
        agent_type__name__icontains='follow',
        is_active=True,
    ).first()

    if not manager:
        return {'skipped': True}

    task = AgentTask.objects.create(
        agent=manager,
        title='Follow-up Management',
        description='Process overdue follow-ups and draft responses',
        task_type='follow_up',
        priority='high',
    )

    run_agent_task.delay(str(task.id))
    return {'task_id': str(task.id)}


@shared_task
def ai_boss_orchestrate():
    """
    AI Boss — central orchestrator.
    Runs periodically to decide which agents should work on what.
    """
    from agents.models import AgentInstance, AgentTask, AgentLog
    from discovery.models import DiscoveredBusiness
    from leads.models import Lead

    logger.info('AI Boss orchestration cycle starting')

    results = {
        'discovery': False,
        'analysis': False,
        'signals': False,
        'qualification': False,
        'followups': False,
    }

    # 1. Discovery — if fewer than 20 new businesses this week
    recent_discoveries = DiscoveredBusiness.objects.filter(
        created_at__gte=timezone.now() - timezone.timedelta(days=7)
    ).count()
    if recent_discoveries < 20:
        run_discovery_cycle.delay()
        results['discovery'] = True

    # 2. Website analysis — if unanalysed businesses exist
    unanalysed = DiscoveredBusiness.objects.filter(
        has_website=True, website__gt=''
    ).exclude(website_quality='good').count()
    if unanalysed > 0:
        run_website_analysis_cycle.delay()
        results['analysis'] = True

    # 3. Signal detection — if businesses without recent signals
    run_signal_detection_cycle.delay()
    results['signals'] = True

    # 4. Lead qualification — if unscored leads exist
    unscored = Lead.objects.filter(score__lte=0, status='new').count()
    if unscored > 0:
        run_lead_qualification_cycle.delay()
        results['qualification'] = True

    # 5. Follow-up management
    from outreach.models import FollowUp
    overdue = FollowUp.objects.filter(status='pending', due_date__lt=timezone.now()).count()
    if overdue > 0:
        run_followup_cycle.delay()
        results['followups'] = True

    logger.info(f'AI Boss orchestration complete: {results}')
    return results
