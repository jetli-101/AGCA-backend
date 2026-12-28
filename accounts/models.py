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


