from django.core.management.base import BaseCommand
from accounts.models import (
    ModuleType, Module, Role, ModuleRoleAuthorization,
    User, UserRole, AgentType, AgentPermission, AgentRole,
)


