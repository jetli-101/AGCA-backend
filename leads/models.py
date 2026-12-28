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


