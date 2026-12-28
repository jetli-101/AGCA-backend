from django.db import models
from accounts.models import UUIDModel, User


class Company(UUIDModel):
    SIZE_CHOICES = [
        ('1-10', '1-10'),
        ('11-50', '11-50'),
        ('50-100', '50-100'),
        ('100-200', '100-200'),
        ('200-500', '200-500'),
        ('500-1000', '500-1,000'),
        ('1000-5000', '1,000-5,000'),
        ('5000+', '5,000+'),
    ]

    name = models.CharField(max_length=255, unique=True)
    website = models.URLField(blank=True, default='')
    industry = models.CharField(max_length=255, blank=True, default='')
    size = models.CharField(max_length=50, choices=SIZE_CHOICES, blank=True, default='')
    description = models.TextField(blank=True, default='')
    logo_url = models.URLField(blank=True, default='')
    linkedin_url = models.URLField(blank=True, default='')
    phone = models.CharField(max_length=30, blank=True, default='')
    email = models.EmailField(blank=True, default='')

    # Address
    address = models.CharField(max_length=500, blank=True, default='')
    city = models.CharField(max_length=100, blank=True, default='')
    state = models.CharField(max_length=100, blank=True, default='')
    country = models.CharField(max_length=100, blank=True, default='')

    # Business info
    annual_revenue = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default='USD')
    founded_year = models.IntegerField(null=True, blank=True)
    technologies = models.JSONField(default=list, blank=True)

    # Status
    is_active = models.BooleanField(default=True)
    is_client = models.BooleanField(default=False)

    # Audit
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='companies_created')
    updated_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='companies_updated')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'companies'
        ordering = ['name']
        verbose_name_plural = 'companies'

    def __str__(self):
        return self.name


class LeadSource(UUIDModel):
    name = models.CharField(max_length=255)
    text_id = models.CharField(max_length=255, unique=True)
    description = models.CharField(max_length=500, blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'lead_sources'
        ordering = ['name']

    def __str__(self):
        return self.name


class LeadTag(UUIDModel):
    name = models.CharField(max_length=100, unique=True)
    color = models.CharField(max_length=7, default='#ea580c')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'lead_tags'
        ordering = ['name']

    def __str__(self):
        return self.name


class Lead(UUIDModel):
    STATUS_CHOICES = [
        ('new', 'New'),
        ('contacted', 'Contacted'),
        ('qualified', 'Qualified'),
        ('unqualified', 'Unqualified'),
        ('nurturing', 'Nurturing'),
        ('converted', 'Converted'),
        ('lost', 'Lost'),
    ]

    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]

    # Basic info
    first_name = models.CharField(max_length=255)
    last_name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=30, blank=True, default='')
    job_title = models.CharField(max_length=255, blank=True, default='')
    linkedin_url = models.URLField(blank=True, default='')

    # Company
    company = models.ForeignKey(Company, null=True, blank=True, on_delete=models.SET_NULL, related_name='leads')
    company_name = models.CharField(max_length=255, blank=True, default='')
    company_website = models.URLField(blank=True, default='')
    company_size = models.CharField(max_length=50, blank=True, default='')
    industry = models.CharField(max_length=255, blank=True, default='')
    country = models.CharField(max_length=100, blank=True, default='')
    city = models.CharField(max_length=100, blank=True, default='')

    # Lead management
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    score = models.IntegerField(default=0)
    source = models.ForeignKey(LeadSource, null=True, blank=True, on_delete=models.SET_NULL, related_name='leads')
    tags = models.ManyToManyField(LeadTag, blank=True, related_name='leads')

    # Assignment
    assigned_to = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='assigned_leads')

    # Conversion
    estimated_value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default='USD')
    converted_at = models.DateTimeField(null=True, blank=True)
    lost_reason = models.CharField(max_length=500, blank=True, default='')

    # Notes
    notes = models.TextField(blank=True, default='')

    # Tracking
    last_contacted_at = models.DateTimeField(null=True, blank=True)
    next_follow_up = models.DateTimeField(null=True, blank=True)

    # Audit
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='leads_created')
    updated_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='leads_updated')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'leads'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.email})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class Client(UUIDModel):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('onboarding', 'Onboarding'),
        ('at_risk', 'At Risk'),
        ('churned', 'Churned'),
        ('paused', 'Paused'),
    ]

    TIER_CHOICES = [
        ('starter', 'Starter'),
        ('professional', 'Professional'),
        ('enterprise', 'Enterprise'),
        ('strategic', 'Strategic'),
    ]

    company = models.OneToOneField(Company, on_delete=models.CASCADE, related_name='client_profile')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='onboarding')
    tier = models.CharField(max_length=20, choices=TIER_CHOICES, default='professional')

    contract_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default='USD')
    contract_start = models.DateField(null=True, blank=True)
    contract_end = models.DateField(null=True, blank=True)
    billing_cycle = models.CharField(max_length=20, default='monthly', blank=True)

    primary_contact_name = models.CharField(max_length=255, blank=True, default='')
    primary_contact_email = models.EmailField(blank=True, default='')
    primary_contact_phone = models.CharField(max_length=30, blank=True, default='')

    health_score = models.IntegerField(default=80)
    last_interaction = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default='')

    account_manager = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='managed_clients')
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='clients_created')
    updated_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='clients_updated')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'clients'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.company.name} ({self.status})"


class LeadActivity(UUIDModel):
    ACTIVITY_TYPES = [
        ('note', 'Note'),
        ('call', 'Call'),
        ('email', 'Email'),
        ('meeting', 'Meeting'),
        ('task', 'Task'),
        ('status_change', 'Status Change'),
        ('score_change', 'Score Change'),
        ('assignment', 'Assignment'),
        ('linkedin', 'LinkedIn'),
        ('system', 'System'),
    ]

    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name='activities')
    activity_type = models.CharField(max_length=20, choices=ACTIVITY_TYPES)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    metadata = models.JSONField(null=True, blank=True)
    performed_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='lead_activities')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'lead_activities'
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.activity_type}] {self.title} - {self.lead}"
