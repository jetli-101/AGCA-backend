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


class BuyingSignal(UUIDModel):
    SIGNAL_TYPES = [
        ('hiring', 'Hiring Tech Staff'),
        ('funding', 'Received Funding'),
        ('expansion', 'Business Expansion'),
        ('rfp', 'Request for Proposal'),
        ('digital_transformation', 'Digital Transformation'),
        ('new_product', 'New Product Launch'),
        ('technology_partner', 'Seeking Tech Partner'),
        ('tender', 'Public Tender'),
        ('operational_challenge', 'Operational Challenge'),
        ('other', 'Other'),
    ]
    CONFIDENCE_CHOICES = [
        ('high', 'High'),
        ('medium', 'Medium'),
        ('low', 'Low'),
    ]

    business = models.ForeignKey(DiscoveredBusiness, on_delete=models.CASCADE, related_name='buying_signals')
    signal_type = models.CharField(max_length=30, choices=SIGNAL_TYPES)
    confidence = models.CharField(max_length=10, choices=CONFIDENCE_CHOICES, default='medium')
    description = models.TextField()
    source_url = models.URLField(max_length=1000, blank=True, default='')
    detected_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'buying_signals'
        ordering = ['-detected_at']

    def __str__(self):
        return f"{self.business.name}: {self.signal_type}"


class WebsiteAnalysis(UUIDModel):
    business = models.OneToOneField(DiscoveredBusiness, on_delete=models.CASCADE, related_name='website_analysis')
    url = models.URLField(max_length=500)
    is_responsive = models.BooleanField(default=True)
    has_ssl = models.BooleanField(default=True)
    has_broken_links = models.BooleanField(default=False)
    performance_score = models.IntegerField(default=0)
    design_quality = models.CharField(max_length=20, choices=[('modern', 'Modern'), ('dated', 'Dated'), ('poor', 'Poor')], default='modern')
    missing_features = models.JSONField(default=list, blank=True)
    findings = models.TextField(blank=True, default='')
    analysed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'website_analyses'
        verbose_name_plural = 'Website analyses'

    def __str__(self):
        return f"Analysis: {self.business.name}"
