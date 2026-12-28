from django.db import models
from accounts.models import UUIDModel, User
from leads.models import Lead, Company, Client


class EmailTemplate(UUIDModel):
    name = models.CharField(max_length=255)
    subject = models.CharField(max_length=500)
    body = models.TextField()
    category = models.CharField(max_length=100, blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='email_templates')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'email_templates'
        ordering = ['name']

    def __str__(self):
        return self.name


class Campaign(UUIDModel):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('scheduled', 'Scheduled'),
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    TYPE_CHOICES = [
        ('email', 'Email'),
        ('linkedin', 'LinkedIn'),
        ('phone', 'Phone'),
        ('multi_channel', 'Multi-Channel'),
    ]

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    campaign_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='email')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    template = models.ForeignKey(EmailTemplate, null=True, blank=True, on_delete=models.SET_NULL, related_name='campaigns')

    scheduled_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    target_leads = models.ManyToManyField(Lead, blank=True, related_name='campaigns')
    target_companies = models.ManyToManyField(Company, blank=True, related_name='campaigns')

    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='campaigns_created')
    updated_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='campaigns_updated')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'campaigns'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class OutreachMessage(UUIDModel):
    CHANNEL_CHOICES = [
        ('email', 'Email'),
        ('linkedin', 'LinkedIn'),
        ('phone', 'Phone'),
        ('sms', 'SMS'),
    ]

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('queued', 'Queued'),
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('opened', 'Opened'),
        ('replied', 'Replied'),
        ('bounced', 'Bounced'),
        ('failed', 'Failed'),
    ]

    campaign = models.ForeignKey(Campaign, null=True, blank=True, on_delete=models.SET_NULL, related_name='messages')
    lead = models.ForeignKey(Lead, null=True, blank=True, on_delete=models.SET_NULL, related_name='outreach_messages')
    company = models.ForeignKey(Company, null=True, blank=True, on_delete=models.SET_NULL, related_name='outreach_messages')

    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES, default='email')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    subject = models.CharField(max_length=500, blank=True, default='')
    body = models.TextField(blank=True, default='')
    recipient_email = models.EmailField(blank=True, default='')
    recipient_name = models.CharField(max_length=255, blank=True, default='')

    sent_at = models.DateTimeField(null=True, blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    replied_at = models.DateTimeField(null=True, blank=True)

    sent_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='sent_messages')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'outreach_messages'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.channel}: {self.subject or 'No subject'} -> {self.recipient_name}"


class FollowUp(UUIDModel):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('skipped', 'Skipped'),
        ('overdue', 'Overdue'),
    ]

    TYPE_CHOICES = [
        ('email', 'Email'),
        ('call', 'Call'),
        ('meeting', 'Meeting'),
        ('linkedin', 'LinkedIn'),
        ('task', 'Task'),
    ]

    lead = models.ForeignKey(Lead, null=True, blank=True, on_delete=models.SET_NULL, related_name='follow_ups')
    company = models.ForeignKey(Company, null=True, blank=True, on_delete=models.SET_NULL, related_name='follow_ups')
    message = models.ForeignKey(OutreachMessage, null=True, blank=True, on_delete=models.SET_NULL, related_name='follow_ups')

    follow_up_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='email')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    subject = models.CharField(max_length=500)
    notes = models.TextField(blank=True, default='')
    due_date = models.DateTimeField()
    completed_at = models.DateTimeField(null=True, blank=True)

    assigned_to = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='follow_ups')
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='follow_ups_created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'follow_ups'
        ordering = ['due_date']

    def __str__(self):
        return f"{self.follow_up_type}: {self.subject}"


class Proposal(UUIDModel):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('pending_review', 'Pending Review'),
        ('approved', 'Approved'),
        ('sent', 'Sent'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired'),
    ]
    TYPE_CHOICES = [
        ('software_development', 'Software Development'),
        ('website_development', 'Website Development'),
        ('mobile_application', 'Mobile Application'),
        ('ecommerce_platform', 'E-Commerce Platform'),
        ('saas_product', 'SaaS Product'),
        ('ai_integration', 'AI Integration'),
        ('business_automation', 'Business Automation'),
        ('digital_transformation', 'Digital Transformation'),
        ('consulting', 'Consulting'),
        ('other', 'Other'),
    ]

    title = models.CharField(max_length=500)
    lead = models.ForeignKey(Lead, null=True, blank=True, on_delete=models.SET_NULL, related_name='proposals')
    company = models.ForeignKey(Company, null=True, blank=True, on_delete=models.SET_NULL, related_name='proposals')
    client = models.ForeignKey(Client, null=True, blank=True, on_delete=models.SET_NULL, related_name='proposals')

    proposal_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='software_development')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')

    client_background = models.TextField(blank=True, default='')
    business_problem = models.TextField(blank=True, default='')
    proposed_solution = models.TextField(blank=True, default='')
    recommended_technology = models.TextField(blank=True, default='')
    functional_requirements = models.TextField(blank=True, default='')
    key_features = models.TextField(blank=True, default='')
    implementation_phases = models.TextField(blank=True, default='')
    business_benefits = models.TextField(blank=True, default='')
    complexity = models.CharField(max_length=20, choices=[('low', 'Low'), ('medium', 'Medium'), ('high', 'High'), ('enterprise', 'Enterprise')], default='medium')
    estimated_timeline = models.CharField(max_length=100, blank=True, default='')
    estimated_value = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=10, default='USD')
    assumptions = models.TextField(blank=True, default='')
    notes = models.TextField(blank=True, default='')

    sent_at = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateField(null=True, blank=True)

    generated_by_agent = models.BooleanField(default=False)
    approved_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='approved_proposals')
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='proposals_created')
    updated_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='proposals_updated')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'proposals'
        ordering = ['-created_at']

    def __str__(self):
        return self.title
