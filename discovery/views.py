from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Avg, Q

from .models import DiscoveredBusiness, BuyingSignal, WebsiteAnalysis
from .serializers import (
    DiscoveredBusinessListSerializer, DiscoveredBusinessDetailSerializer,
    DiscoveredBusinessCreateUpdateSerializer,
    BuyingSignalSerializer, WebsiteAnalysisSerializer,
)
from accounts.models import AuditLog


