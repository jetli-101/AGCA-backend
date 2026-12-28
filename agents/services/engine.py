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


