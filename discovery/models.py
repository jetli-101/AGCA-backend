from django.db import models
from accounts.models import UUIDModel, User
from leads.models import Company


class DiscoveredBusiness(UUIDModel):
    STATUS_CHOICES = [
        ('new', 'New'),
        ('researching', 'Researching'),
        ('qualified', 'Qualified'),
        ('converted', 'Converted to Lead'),
        ('rejected', 'Rejected'),
        ('duplicate', 'Duplicate'),
    ]

    name = models.CharField(max_length=500)
    website = models.URLField(max_length=500, blank=True, default='')
    industry = models.CharField(max_length=200, blank=True, default='')
    country = models.CharField(max_length=100)
    city = models.CharField(max_length=200, blank=True, default='')
    description = models.TextField(blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')

    business_size = models.CharField(max_length=50, blank=True, default='')
    has_website = models.BooleanField(default=True)
    website_quality = models.CharField(max_length=20, choices=[('good', 'Good'), ('average', 'Average'), ('poor', 'Poor'), ('none', 'None')], default='average')
    has_ecommerce = models.BooleanField(default=False)
    has_booking = models.BooleanField(default=False)
    has_mobile_app = models.BooleanField(default=False)
    social_media_only = models.BooleanField(default=False)

    discovery_source = models.CharField(max_length=200, blank=True, default='')
    source_url = models.URLField(max_length=1000, blank=True, default='')
    discovery_method = models.CharField(max_length=100, blank=True, default='')

    opportunity_score = models.IntegerField(default=0)
    opportunity_summary = models.TextField(blank=True, default='')
    technology_gaps = models.JSONField(default=list, blank=True)
    recommended_services = models.JSONField(default=list, blank=True)

    contact_name = models.CharField(max_length=255, blank=True, default='')
    contact_email = models.EmailField(blank=True, default='')
    contact_phone = models.CharField(max_length=50, blank=True, default='')
    contact_role = models.CharField(max_length=200, blank=True, default='')

    company = models.ForeignKey(Company, null=True, blank=True, on_delete=models.SET_NULL, related_name='discoveries')
    discovered_by_agent = models.BooleanField(default=False)
    agent_name = models.CharField(max_length=100, blank=True, default='')

    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='discoveries_created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'discovered_businesses'
        ordering = ['-created_at']
        verbose_name_plural = 'Discovered businesses'

    def __str__(self):
        return f"{self.name} ({self.country})"


