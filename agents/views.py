from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes as perm_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Avg, Sum, Q
from django.utils import timezone

from .models import AgentInstance, AgentTask, AgentLog
from .serializers import (
    AgentInstanceListSerializer, AgentInstanceDetailSerializer, AgentInstanceCreateUpdateSerializer,
    AgentTaskSerializer, AgentTaskCreateSerializer, AgentLogSerializer,
)
from accounts.models import AuditLog
from .services.ai_service import check_ollama_available


