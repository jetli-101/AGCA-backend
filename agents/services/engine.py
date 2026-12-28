import json
import logging
import time
from django.utils import timezone
from agents.models import AgentInstance, AgentTask, AgentLog

logger = logging.getLogger(__name__)

AGENT_RUNNERS = {}


def register_runner(agent_type_name: str):
    def decorator(func):
        AGENT_RUNNERS[agent_type_name.lower()] = func
        return func
    return decorator


def execute_task(task: AgentTask) -> dict:
    agent = task.agent
    agent_type = agent.agent_type.name.lower() if agent.agent_type else ''

    runner = AGENT_RUNNERS.get(agent_type)
    if not runner:
        for key, func in AGENT_RUNNERS.items():
            if key in agent_type or agent_type in key:
                runner = func
                break

    if not runner:
        runner = _default_runner

    task.status = 'in_progress'
    task.started_at = timezone.now()
    task.save(update_fields=['status', 'started_at'])

    agent.status = 'running'
    agent.last_run_at = timezone.now()
    agent.save(update_fields=['status', 'last_run_at'])

    _log(agent, task, 'info', f'Starting task: {task.title}')

    start = time.time()
    try:
        result = runner(agent, task)
        duration = time.time() - start

        task.status = 'completed'
        task.output_data = result
        task.completed_at = timezone.now()
        task.duration_seconds = duration
        task.save(update_fields=['status', 'output_data', 'completed_at', 'duration_seconds'])

        agent.status = 'idle'
        agent.total_tasks += 1
        agent.successful_tasks += 1
        avg = agent.avg_response_time or 0
        agent.avg_response_time = (avg * (agent.total_tasks - 1) + duration) / agent.total_tasks
        agent.save(update_fields=['status', 'total_tasks', 'successful_tasks', 'avg_response_time'])

        _log(agent, task, 'info', f'Task completed in {duration:.1f}s')
        return result

    except Exception as e:
        duration = time.time() - start
        error_msg = str(e)[:500]

        task.status = 'failed'
        task.error_message = error_msg
        task.completed_at = timezone.now()
        task.duration_seconds = duration
        task.save(update_fields=['status', 'error_message', 'completed_at', 'duration_seconds'])

        agent.status = 'error'
        agent.total_tasks += 1
        agent.failed_tasks += 1
        agent.save(update_fields=['status', 'total_tasks', 'failed_tasks'])

        _log(agent, task, 'error', f'Task failed: {error_msg}')
        raise


def _log(agent: AgentInstance, task: AgentTask, level: str, message: str):
    AgentLog.objects.create(agent=agent, task=task, level=level, message=message)


def _default_runner(agent: AgentInstance, task: AgentTask) -> dict:
    from agents.services.ai_service import call_ollama
    prompt = f'You are {agent.name}. {agent.description}\n\nTask: {task.title}\n{task.description or ""}'
    if task.input_data:
        prompt += f'\n\nInput data: {json.dumps(task.input_data)}'
    response = call_ollama(prompt, system_prompt='You are a helpful AI business agent. Be concise and actionable.')
    return {'response': response}
