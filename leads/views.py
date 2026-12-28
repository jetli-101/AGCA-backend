from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q, Count, Sum, Avg
from django.db.models.functions import TruncMonth, TruncDate
from django.utils import timezone
from datetime import timedelta

from .models import Lead, LeadSource, LeadTag, LeadActivity, Company, Client
from .serializers import (
    LeadListSerializer, LeadDetailSerializer, LeadCreateSerializer, LeadUpdateSerializer,
    LeadSourceSerializer, LeadTagSerializer, LeadActivitySerializer,
    CompanyListSerializer, CompanyDetailSerializer, CompanyCreateUpdateSerializer,
    ClientListSerializer, ClientDetailSerializer, ClientCreateUpdateSerializer,
)
from accounts.models import AuditLog


