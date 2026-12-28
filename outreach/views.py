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


