from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import (
    User, Role, UserRole, Module, ModuleType,
    ModuleRoleAuthorization, UserGroup, AgentType, AgentRole, AgentPermission,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['email', 'first_name', 'last_name', 'is_active', 'date_joined']
    search_fields = ['email', 'first_name', 'last_name']
    ordering = ['-date_joined']


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ['name', 'text_id', 'is_active']
    search_fields = ['name', 'text_id']


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ['user', 'role']
    list_filter = ['role']


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ['name', 'text_id', 'header', 'parent', 'order_no', 'is_active']
    list_filter = ['header', 'is_active', 'module_type']
    search_fields = ['name', 'text_id']
    ordering = ['order_no']


@admin.register(ModuleType)
class ModuleTypeAdmin(admin.ModelAdmin):
    list_display = ['text_id']


@admin.register(ModuleRoleAuthorization)
class ModuleRoleAuthorizationAdmin(admin.ModelAdmin):
    list_display = ['subject', 'role', 'scopes', 'is_granted']
    list_filter = ['role', 'is_granted']


@admin.register(UserGroup)
class UserGroupAdmin(admin.ModelAdmin):
    list_display = ['name', 'text_id', 'is_active']


@admin.register(AgentType)
class AgentTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'text_id', 'is_active']


@admin.register(AgentRole)
class AgentRoleAdmin(admin.ModelAdmin):
    list_display = ['agent_type', 'role']


@admin.register(AgentPermission)
class AgentPermissionAdmin(admin.ModelAdmin):
    list_display = ['agent_type', 'permission', 'resource', 'is_granted', 'requires_approval']
    list_filter = ['agent_type', 'requires_approval']
