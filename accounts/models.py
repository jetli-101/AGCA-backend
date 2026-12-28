import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models


class UUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class ModuleType(UUIDModel):
    text_id = models.CharField(max_length=100, unique=True)
    created_by = models.ForeignKey(
        'User', null=True, blank=True, on_delete=models.SET_NULL, related_name='module_types_created'
    )
    updated_by = models.ForeignKey(
        'User', null=True, blank=True, on_delete=models.SET_NULL, related_name='module_types_updated'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'module_types'
        ordering = ['text_id']

    def __str__(self):
        return self.text_id


class Module(UUIDModel):
    name = models.CharField(max_length=255)
    text_id = models.CharField(max_length=255, unique=True)
    description = models.CharField(max_length=500, blank=True, null=True)
    header = models.CharField(max_length=255, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    module_type = models.ForeignKey(ModuleType, on_delete=models.CASCADE, related_name='modules')
    parent = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name='children'
    )
    url_path = models.CharField(max_length=500, blank=True, null=True)
    icon = models.CharField(max_length=100, blank=True, null=True)
    order_no = models.IntegerField(default=0)
    is_non_module = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        'User', null=True, blank=True, on_delete=models.SET_NULL, related_name='modules_created'
    )
    updated_by = models.ForeignKey(
        'User', null=True, blank=True, on_delete=models.SET_NULL, related_name='modules_updated'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'modules'
        ordering = ['order_no', 'name']

    def __str__(self):
        return f"{self.name} ({self.text_id})"


class Role(UUIDModel):
    name = models.CharField(max_length=255)
    text_id = models.CharField(max_length=255, unique=True)
    description = models.CharField(max_length=500, blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        'User', null=True, blank=True, on_delete=models.SET_NULL, related_name='roles_created'
    )
    updated_by = models.ForeignKey(
        'User', null=True, blank=True, on_delete=models.SET_NULL, related_name='roles_updated'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'roles'
        ordering = ['name']

    def __str__(self):
        return self.name


class ModuleRoleAuthorization(UUIDModel):
    subject = models.CharField(max_length=255)
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name='authorizations')
    scopes = models.JSONField(default=list)
    actions = models.JSONField(default=list, blank=True)
    is_granted = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'module_role_authorizations'
        unique_together = [['subject', 'role']]
        ordering = ['subject']

    def __str__(self):
        return f"{self.role.name} -> {self.subject}"


class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    is_active = models.BooleanField(default=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        db_table = 'users'

    def __str__(self):
        return self.email

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.email


class UserRole(UUIDModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user_roles')
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name='role_users')
    created_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='user_roles_created'
    )
    updated_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='user_roles_updated'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_roles'
        unique_together = [['user', 'role']]

    def __str__(self):
        return f"{self.user.email} -> {self.role.name}"


class UserGroup(UUIDModel):
    name = models.CharField(max_length=255)
    text_id = models.CharField(max_length=255, unique=True)
    description = models.CharField(max_length=500, blank=True, default='')
    is_active = models.BooleanField(default=True)
    members = models.ManyToManyField(User, blank=True, related_name='groups_membership')
    created_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='groups_created'
    )
    updated_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='groups_updated'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_groups'
        ordering = ['name']

    def __str__(self):
        return self.name


# --- AI Agent Permission Models ---

class AgentType(UUIDModel):
    name = models.CharField(max_length=255)
    text_id = models.CharField(max_length=255, unique=True)
    description = models.CharField(max_length=500, blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agent_types'
        ordering = ['name']

    def __str__(self):
        return self.name


class AgentRole(UUIDModel):
    """Maps AI agents to roles — controls what modules/data each agent can access."""
    agent_type = models.ForeignKey(AgentType, on_delete=models.CASCADE, related_name='agent_roles')
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name='agent_roles')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'agent_roles'
        unique_together = [['agent_type', 'role']]

    def __str__(self):
        return f"{self.agent_type.name} -> {self.role.name}"


class AgentPermission(UUIDModel):
    """Fine-grained permissions for what an AI agent can do."""
    agent_type = models.ForeignKey(AgentType, on_delete=models.CASCADE, related_name='permissions')
    permission = models.CharField(max_length=255)
    resource = models.CharField(max_length=255, blank=True, default='*')
    is_granted = models.BooleanField(default=True)
    requires_approval = models.BooleanField(default=False)
    description = models.CharField(max_length=500, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agent_permissions'
        unique_together = [['agent_type', 'permission', 'resource']]
        ordering = ['agent_type', 'permission']

    def __str__(self):
        prefix = "[APPROVAL] " if self.requires_approval else ""
        return f"{prefix}{self.agent_type.name}: {self.permission} on {self.resource}"


class AuditLog(UUIDModel):
    ACTION_CHOICES = [
        ('create', 'Create'),
        ('update', 'Update'),
        ('delete', 'Delete'),
        ('login', 'Login'),
        ('logout', 'Logout'),
        ('password_change', 'Password Change'),
        ('role_change', 'Role Change'),
        ('permission_change', 'Permission Change'),
        ('export', 'Export'),
        ('system', 'System'),
    ]

    user = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='audit_logs'
    )
    action_type = models.CharField(max_length=50, choices=ACTION_CHOICES)
    entity_name = models.CharField(max_length=255)
    entity_id = models.CharField(max_length=255, blank=True, default='')
    description = models.TextField(blank=True, default='')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default='')
    old_values = models.JSONField(null=True, blank=True)
    new_values = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'audit_logs'
        ordering = ['-created_at']

    def __str__(self):
        actor = self.user.email if self.user else 'System'
        return f"[{self.action_type}] {actor} - {self.entity_name}"

    @classmethod
    def log(cls, user=None, action_type='system', entity_name='', entity_id='',
            description='', request=None, old_values=None, new_values=None):
        ip_address = None
        user_agent = ''
        if request:
            ip_address = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR', ''))
            if ip_address and ',' in ip_address:
                ip_address = ip_address.split(',')[0].strip()
            user_agent = request.META.get('HTTP_USER_AGENT', '')
        return cls.objects.create(
            user=user, action_type=action_type, entity_name=entity_name,
            entity_id=str(entity_id), description=description,
            ip_address=ip_address, user_agent=user_agent,
            old_values=old_values, new_values=new_values,
        )
