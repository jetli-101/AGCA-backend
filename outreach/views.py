from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Q
from django.utils import timezone

from django.db.models import Sum

from .models import EmailTemplate, Campaign, OutreachMessage, FollowUp, Proposal
from .serializers import (
    EmailTemplateSerializer,
    CampaignListSerializer, CampaignDetailSerializer, CampaignCreateUpdateSerializer,
    OutreachMessageListSerializer, OutreachMessageCreateSerializer,
    FollowUpSerializer,
    ProposalListSerializer, ProposalDetailSerializer, ProposalCreateUpdateSerializer,
)
from accounts.models import AuditLog


class EmailTemplateViewSet(viewsets.ModelViewSet):
    queryset = EmailTemplate.objects.all()
    serializer_class = EmailTemplateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        template = serializer.save(created_by=self.request.user)
        AuditLog.log(
            user=self.request.user, action_type='create', entity_name='EmailTemplate',
            entity_id=str(template.id), description=f'Created template: {template.name}',
            request=self.request,
        )

    def perform_destroy(self, instance):
        AuditLog.log(
            user=self.request.user, action_type='delete', entity_name='EmailTemplate',
            entity_id=str(instance.id), description=f'Deleted template: {instance.name}',
            request=self.request,
        )
        instance.delete()


class CampaignViewSet(viewsets.ModelViewSet):
    queryset = Campaign.objects.select_related('template', 'created_by', 'updated_by')
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return CampaignCreateUpdateSerializer
        if self.action == 'retrieve':
            return CampaignDetailSerializer
        return CampaignListSerializer

    def perform_create(self, serializer):
        campaign = serializer.save(created_by=self.request.user, updated_by=self.request.user)
        AuditLog.log(
            user=self.request.user, action_type='create', entity_name='Campaign',
            entity_id=str(campaign.id), description=f'Created campaign: {campaign.name}',
            request=self.request,
        )

    def perform_update(self, serializer):
        campaign = serializer.save(updated_by=self.request.user)
        AuditLog.log(
            user=self.request.user, action_type='update', entity_name='Campaign',
            entity_id=str(campaign.id), description=f'Updated campaign: {campaign.name}',
            request=self.request,
        )

    def perform_destroy(self, instance):
        AuditLog.log(
            user=self.request.user, action_type='delete', entity_name='Campaign',
            entity_id=str(instance.id), description=f'Deleted campaign: {instance.name}',
            request=self.request,
        )
        instance.delete()

    @action(detail=False, methods=['get'])
    def stats(self, request):
        campaigns = Campaign.objects.all()
        total = campaigns.count()
        active = campaigns.filter(status='active').count()
        draft = campaigns.filter(status='draft').count()
        completed = campaigns.filter(status='completed').count()

