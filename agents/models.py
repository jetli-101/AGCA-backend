from django.db import models
from accounts.models import UUIDModel, AgentType, User


class AgentInstance(UUIDModel):
    STATUS_CHOICES = [
        ('idle', 'Idle'),
        ('running', 'Running'),
        ('paused', 'Paused'),
        ('error', 'Error'),
        ('disabled', 'Disabled'),
    ]

    agent_type = models.ForeignKey(AgentType, on_delete=models.CASCADE, related_name='instances')
    name = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='idle')
    description = models.TextField(blank=True, default='')
    configuration = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)
    last_run_at = models.DateTimeField(null=True, blank=True)
    total_tasks = models.IntegerField(default=0)
    successful_tasks = models.IntegerField(default=0)
    failed_tasks = models.IntegerField(default=0)
    avg_response_time = models.FloatField(default=0.0)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_agents')
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='updated_agents')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agent_instances'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    @property
    def success_rate(self):
        if self.total_tasks == 0:
            return 0.0
        return round((self.successful_tasks / self.total_tasks) * 100, 1)


