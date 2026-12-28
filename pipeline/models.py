from django.db import models
from accounts.models import UUIDModel, User
from leads.models import Lead, Company


class PipelineStage(UUIDModel):
    name = models.CharField(max_length=100)
    text_id = models.CharField(max_length=100, unique=True)
    order = models.IntegerField(default=0)
    probability = models.IntegerField(default=0)
    color = models.CharField(max_length=7, default='#ea580c')
    description = models.CharField(max_length=500, blank=True, default='')
    is_active = models.BooleanField(default=True)
    is_won = models.BooleanField(default=False)
    is_lost = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'pipeline_stages'
        ordering = ['order']

    def __str__(self):
        return self.name


