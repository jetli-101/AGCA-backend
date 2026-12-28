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

        AuditLog.log(
            user=self.request.user, action_type='update', entity_name='Deal',
            entity_id=str(deal.id), description=f'Updated deal: {deal.title}',
            request=self.request,
        )

    def perform_destroy(self, instance):
        AuditLog.log(
            user=self.request.user, action_type='delete', entity_name='Deal',
            entity_id=str(instance.id), description=f'Deleted deal: {instance.title}',
            request=self.request,
        )
        instance.delete()

    @action(detail=True, methods=['post'])
    def move_stage(self, request, pk=None):
        deal = self.get_object()
        stage_id = request.data.get('stage_id')
        if not stage_id:
            return Response({'error': 'stage_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            new_stage = PipelineStage.objects.get(id=stage_id)
        except PipelineStage.DoesNotExist:
            return Response({'error': 'Stage not found'}, status=status.HTTP_404_NOT_FOUND)

        old_stage = deal.stage
        deal.stage = new_stage
        deal.probability = new_stage.probability
        if new_stage.is_won:
            deal.actual_close_date = timezone.now().date()
        elif new_stage.is_lost:
            deal.actual_close_date = timezone.now().date()
        deal.updated_by = request.user
        deal.save()

        DealActivity.objects.create(
            deal=deal, activity_type='stage_change',
            title=f'Moved from {old_stage.name} to {new_stage.name}',
            performed_by=request.user,
            metadata={'old_stage': str(old_stage.id), 'new_stage': str(new_stage.id)},
        )

        return Response(DealDetailSerializer(deal).data)

    @action(detail=True, methods=['post'])
    def add_activity(self, request, pk=None):
        deal = self.get_object()
        serializer = DealActivitySerializer(data={**request.data, 'deal': deal.id})
        serializer.is_valid(raise_exception=True)
        serializer.save(performed_by=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        deals = Deal.objects.all()
        total = deals.count()
        total_value = float(deals.aggregate(v=Sum('value'))['v'] or 0)
        weighted = float(deals.aggregate(v=Sum('weighted_value'))['v'] or 0)
        avg_value = float(deals.aggregate(v=Avg('value'))['v'] or 0)

        won_stages = PipelineStage.objects.filter(is_won=True).values_list('id', flat=True)
        lost_stages = PipelineStage.objects.filter(is_lost=True).values_list('id', flat=True)
        won = deals.filter(stage_id__in=won_stages).count()
        lost = deals.filter(stage_id__in=lost_stages).count()
        open_deals = deals.exclude(stage_id__in=list(won_stages) + list(lost_stages))
        open_count = open_deals.count()
        open_value = float(open_deals.aggregate(v=Sum('value'))['v'] or 0)

        win_rate = round((won / (won + lost) * 100), 1) if (won + lost) > 0 else 0

        overdue = deals.filter(
            expected_close_date__lt=timezone.now().date()
        ).exclude(stage_id__in=list(won_stages) + list(lost_stages)).count()

        by_stage = list(
            deals.values('stage__name', 'stage__color', 'stage__order')
            .annotate(count=Count('id'), total=Sum('value'))
            .order_by('stage__order')
        )

        by_priority = list(
            deals.values('priority')
            .annotate(count=Count('id'), total=Sum('value'))
            .order_by('priority')
        )

        by_month = list(
            deals.annotate(month=TruncMonth('created_at'))
            .values('month')
            .annotate(count=Count('id'), total=Sum('value'))
            .order_by('month')
        )

