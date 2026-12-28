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


