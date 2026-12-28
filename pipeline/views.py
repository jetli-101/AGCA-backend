from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Sum, Avg, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone
from datetime import timedelta

from .models import PipelineStage, Deal, DealActivity
from .serializers import (
    PipelineStageSerializer, DealListSerializer, DealDetailSerializer,
    DealCreateUpdateSerializer, DealActivitySerializer,
)
from accounts.models import AuditLog


class PipelineStageViewSet(viewsets.ModelViewSet):
    queryset = PipelineStage.objects.all()
    serializer_class = PipelineStageSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None


class DealViewSet(viewsets.ModelViewSet):
    queryset = Deal.objects.select_related('stage', 'lead', 'company', 'owner', 'created_by', 'updated_by')
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return DealCreateUpdateSerializer
        if self.action == 'retrieve':
            return DealDetailSerializer
        return DealListSerializer

    def perform_create(self, serializer):
        deal = serializer.save(created_by=self.request.user, updated_by=self.request.user)
        DealActivity.objects.create(
            deal=deal, activity_type='system', title='Deal created',
            description=f'Deal created by {self.request.user.full_name}',
            performed_by=self.request.user,
        )
        AuditLog.log(
            user=self.request.user, action_type='create', entity_name='Deal',
            entity_id=str(deal.id), description=f'Created deal: {deal.title}',
            request=self.request,
        )

    def perform_update(self, serializer):
        old_stage = serializer.instance.stage_id
        old_value = serializer.instance.value
        deal = serializer.save(updated_by=self.request.user)

        if str(deal.stage_id) != str(old_stage):
            DealActivity.objects.create(
                deal=deal, activity_type='stage_change',
                title=f'Stage changed to {deal.stage.name}',
                performed_by=self.request.user,
                metadata={'old_stage': str(old_stage), 'new_stage': str(deal.stage_id)},
            )
        if deal.value != old_value:
            DealActivity.objects.create(
                deal=deal, activity_type='value_change',
                title=f'Value changed to {deal.currency} {deal.value}',
                performed_by=self.request.user,
                metadata={'old_value': str(old_value), 'new_value': str(deal.value)},
            )

