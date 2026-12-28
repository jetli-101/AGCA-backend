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


class Deal(UUIDModel):
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]

    CURRENCY_CHOICES = [
        ('USD', 'USD'), ('EUR', 'EUR'), ('GBP', 'GBP'),
        ('UGX', 'UGX'), ('KES', 'KES'), ('NGN', 'NGN'),
        ('ZAR', 'ZAR'), ('AED', 'AED'), ('INR', 'INR'),
        ('CAD', 'CAD'), ('AUD', 'AUD'),
    ]

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')

    lead = models.ForeignKey(Lead, null=True, blank=True, on_delete=models.SET_NULL, related_name='deals')
    company = models.ForeignKey(Company, null=True, blank=True, on_delete=models.SET_NULL, related_name='deals')
    stage = models.ForeignKey(PipelineStage, on_delete=models.PROTECT, related_name='deals')

    value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    weighted_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    probability = models.IntegerField(default=0)
    expected_close_date = models.DateField(null=True, blank=True)
    actual_close_date = models.DateField(null=True, blank=True)
    lost_reason = models.CharField(max_length=500, blank=True, default='')

    owner = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='owned_deals')
    source = models.CharField(max_length=100, blank=True, default='')

    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='deals_created')
    updated_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='deals_updated')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'deals'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.stage.name}"

    def save(self, *args, **kwargs):
        self.weighted_value = (self.value * self.probability) / 100
        super().save(*args, **kwargs)


class DealActivity(UUIDModel):
    ACTIVITY_TYPES = [
        ('note', 'Note'),
        ('call', 'Call'),
        ('email', 'Email'),
        ('meeting', 'Meeting'),
        ('stage_change', 'Stage Change'),
        ('value_change', 'Value Change'),
        ('system', 'System'),
    ]

    deal = models.ForeignKey(Deal, on_delete=models.CASCADE, related_name='activities')
    activity_type = models.CharField(max_length=20, choices=ACTIVITY_TYPES)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    metadata = models.JSONField(null=True, blank=True)
    performed_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'deal_activities'
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.activity_type}] {self.title}"
