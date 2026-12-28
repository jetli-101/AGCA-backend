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


class LeadViewSet(viewsets.ModelViewSet):
    queryset = Lead.objects.select_related('source', 'assigned_to', 'created_by', 'updated_by').prefetch_related('tags')
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action == 'create':
            return LeadCreateSerializer
        if self.action in ('update', 'partial_update'):
            return LeadUpdateSerializer
        if self.action == 'retrieve':
            return LeadDetailSerializer
        return LeadListSerializer

    def perform_create(self, serializer):
        lead = serializer.save(created_by=self.request.user, updated_by=self.request.user)
        LeadActivity.objects.create(
            lead=lead, activity_type='system', title='Lead created',
            description=f'Lead created by {self.request.user.full_name}',
            performed_by=self.request.user,
        )
        AuditLog.log(
            user=self.request.user, action_type='create', entity_name='Lead',
            entity_id=str(lead.id), description=f'Created lead: {lead.full_name}',
            request=self.request,
        )

    def perform_update(self, serializer):
        old_status = serializer.instance.status
        old_assigned = serializer.instance.assigned_to_id
        lead = serializer.save(updated_by=self.request.user)

        if lead.status != old_status:
            LeadActivity.objects.create(
                lead=lead, activity_type='status_change',
                title=f'Status changed to {lead.get_status_display()}',
                description=f'Changed from {old_status} to {lead.status}',
                performed_by=self.request.user,
                metadata={'old_status': old_status, 'new_status': lead.status},
            )

        if lead.assigned_to_id != old_assigned:
            name = lead.assigned_to.full_name if lead.assigned_to else 'Unassigned'
            LeadActivity.objects.create(
                lead=lead, activity_type='assignment',
                title=f'Assigned to {name}',
                performed_by=self.request.user,
            )

        AuditLog.log(
            user=self.request.user, action_type='update', entity_name='Lead',
            entity_id=str(lead.id), description=f'Updated lead: {lead.full_name}',
            request=self.request,
        )

    def perform_destroy(self, instance):
        AuditLog.log(
            user=self.request.user, action_type='delete', entity_name='Lead',
            entity_id=str(instance.id), description=f'Deleted lead: {instance.full_name}',
            request=self.request,
        )
        instance.delete()

    @action(detail=True, methods=['post'])
    def add_activity(self, request, pk=None):
        lead = self.get_object()
        serializer = LeadActivitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(lead=lead, performed_by=request.user)
        if serializer.validated_data.get('activity_type') in ('call', 'email', 'meeting', 'linkedin'):
            lead.last_contacted_at = timezone.now()
            lead.save(update_fields=['last_contacted_at'])
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def convert(self, request, pk=None):
        lead = self.get_object()
        if lead.status == 'converted':
            return Response({'error': 'Lead is already converted'}, status=status.HTTP_400_BAD_REQUEST)
        lead.status = 'converted'
        lead.converted_at = timezone.now()
        lead.updated_by = request.user
        lead.save()
        LeadActivity.objects.create(
            lead=lead, activity_type='status_change', title='Lead converted',
            description=f'Converted by {request.user.full_name}',
            performed_by=request.user,
        )
        AuditLog.log(
            user=request.user, action_type='update', entity_name='Lead',
            entity_id=str(lead.id), description=f'Converted lead: {lead.full_name}',
            request=request,
        )
        return Response(LeadDetailSerializer(lead).data)

    @action(detail=True, methods=['post'])
    def mark_lost(self, request, pk=None):
        lead = self.get_object()
        reason = request.data.get('reason', '')
        lead.status = 'lost'
        lead.lost_reason = reason
        lead.updated_by = request.user
        lead.save()
        LeadActivity.objects.create(
            lead=lead, activity_type='status_change', title='Lead marked as lost',
            description=f'Reason: {reason}' if reason else 'Marked as lost',
            performed_by=request.user,
        )
        return Response(LeadDetailSerializer(lead).data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        now = timezone.now()
        thirty_days_ago = now - timedelta(days=30)
        leads = Lead.objects.all()

        total = leads.count()
        by_status = list(leads.values('status').annotate(count=Count('id')).order_by('-count'))
        by_priority = list(leads.values('priority').annotate(count=Count('id')).order_by('-count'))
        by_source = list(
            leads.filter(source__isnull=False)
            .values('source__name')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )
        by_industry = list(
            leads.exclude(industry='')
            .values('industry')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )
        by_country = list(
            leads.exclude(country='')
            .values('country')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )

        new_count = leads.filter(status='new').count()
        qualified_count = leads.filter(status='qualified').count()
        converted_count = leads.filter(status='converted').count()
        lost_count = leads.filter(status='lost').count()
        this_month = leads.filter(created_at__gte=now.replace(day=1, hour=0, minute=0, second=0)).count()

        total_value = leads.aggregate(total=Sum('estimated_value'))['total'] or 0
        avg_score = leads.aggregate(avg=Avg('score'))['avg'] or 0

        leads_by_month = list(
            leads.filter(created_at__gte=now - timedelta(days=180))
            .annotate(month=TruncMonth('created_at'))
            .values('month')
            .annotate(count=Count('id'))
            .order_by('month')
        )
        for item in leads_by_month:
            item['month'] = item['month'].isoformat()

        leads_by_day = list(
            leads.filter(created_at__gte=thirty_days_ago)
            .annotate(day=TruncDate('created_at'))
            .values('day')
            .annotate(count=Count('id'))
            .order_by('day')
        )
        for item in leads_by_day:
            item['day'] = item['day'].isoformat()

        conversion_rate = round((converted_count / total * 100), 1) if total > 0 else 0

        unassigned = leads.filter(assigned_to__isnull=True).count()
        overdue_follow_ups = leads.filter(next_follow_up__lt=now, status__in=['new', 'contacted', 'qualified', 'nurturing']).count()

        top_assignees = list(
            leads.filter(assigned_to__isnull=False)
            .values('assigned_to__first_name', 'assigned_to__last_name', 'assigned_to__email')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )

        return Response({
            'total': total,
            'new': new_count,
            'qualified': qualified_count,
            'converted': converted_count,
            'lost': lost_count,
            'this_month': this_month,
            'total_value': float(total_value),
            'avg_score': round(float(avg_score), 1),
            'conversion_rate': conversion_rate,
            'unassigned': unassigned,
            'overdue_follow_ups': overdue_follow_ups,
            'by_status': by_status,
            'by_priority': by_priority,
            'by_source': [{'name': s['source__name'], 'count': s['count']} for s in by_source],
            'by_industry': by_industry,
            'by_country': by_country,
            'leads_by_month': leads_by_month,
            'leads_by_day': leads_by_day,
            'top_assignees': [
                {
                    'name': f"{a['assigned_to__first_name']} {a['assigned_to__last_name']}".strip() or a['assigned_to__email'],
                    'email': a['assigned_to__email'],
                    'count': a['count'],
                }
                for a in top_assignees
            ],
        })


class LeadSourceViewSet(viewsets.ModelViewSet):
    queryset = LeadSource.objects.all()
    serializer_class = LeadSourceSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None


class LeadTagViewSet(viewsets.ModelViewSet):
    queryset = LeadTag.objects.all()
    serializer_class = LeadTagSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None


class LeadActivityViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = LeadActivitySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        lead_id = self.kwargs.get('lead_pk')
        if lead_id:
            return LeadActivity.objects.filter(lead_id=lead_id).select_related('performed_by')
        return LeadActivity.objects.none()


class CompanyViewSet(viewsets.ModelViewSet):
    queryset = Company.objects.all()
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return CompanyCreateUpdateSerializer
        if self.action == 'retrieve':
            return CompanyDetailSerializer
        return CompanyListSerializer

    def perform_create(self, serializer):
        company = serializer.save(created_by=self.request.user, updated_by=self.request.user)
        AuditLog.log(
            user=self.request.user, action_type='create', entity_name='Company',
            entity_id=str(company.id), description=f'Created company: {company.name}',
            request=self.request,
        )

    def perform_update(self, serializer):
        company = serializer.save(updated_by=self.request.user)
        AuditLog.log(
            user=self.request.user, action_type='update', entity_name='Company',
            entity_id=str(company.id), description=f'Updated company: {company.name}',
            request=self.request,
        )

    def perform_destroy(self, instance):
        AuditLog.log(
            user=self.request.user, action_type='delete', entity_name='Company',
            entity_id=str(instance.id), description=f'Deleted company: {instance.name}',
            request=self.request,
        )
        instance.delete()

    @action(detail=False, methods=['get'])
    def stats(self, request):
        companies = Company.objects.all()
        total = companies.count()
        clients = companies.filter(is_client=True).count()
        prospects = companies.filter(is_client=False).count()

        by_industry = list(
            companies.exclude(industry='')
            .values('industry')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )
        by_country = list(
            companies.exclude(country='')
            .values('country')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )
        by_size = list(
            companies.exclude(size='')
            .values('size')
            .annotate(count=Count('id'))
            .order_by('-count')
        )

        total_leads = Lead.objects.filter(company__isnull=False).count()
        total_pipeline = float(
            Lead.objects.filter(company__isnull=False).aggregate(total=Sum('estimated_value'))['total'] or 0
        )

        top_companies = list(
            companies.annotate(
                lead_count=Count('leads'),
                pipeline=Sum('leads__estimated_value'),
            )
            .order_by('-lead_count')[:10]
            .values('id', 'name', 'industry', 'lead_count', 'pipeline')
        )
        for c in top_companies:
            c['id'] = str(c['id'])
            c['pipeline'] = float(c['pipeline'] or 0)

        return Response({
            'total': total,
            'clients': clients,
            'prospects': prospects,
            'total_leads': total_leads,
            'total_pipeline': total_pipeline,
            'by_industry': by_industry,
            'by_country': by_country,
            'by_size': by_size,
            'top_companies': top_companies,
        })


class ClientViewSet(viewsets.ModelViewSet):
    queryset = Client.objects.select_related('company', 'account_manager', 'created_by', 'updated_by')
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return ClientCreateUpdateSerializer
        if self.action == 'retrieve':
            return ClientDetailSerializer
        return ClientListSerializer

    def perform_create(self, serializer):
        client = serializer.save(created_by=self.request.user, updated_by=self.request.user)
        client.company.is_client = True
        client.company.save()
        AuditLog.log(
            user=self.request.user, action_type='create', entity_name='Client',
            entity_id=str(client.id), description=f'Created client: {client.company.name}',
            request=self.request,
        )

    def perform_update(self, serializer):
        client = serializer.save(updated_by=self.request.user)
        AuditLog.log(
            user=self.request.user, action_type='update', entity_name='Client',
            entity_id=str(client.id), description=f'Updated client: {client.company.name}',
            request=self.request,
        )

    def perform_destroy(self, instance):
        instance.company.is_client = False
        instance.company.save()
        AuditLog.log(
            user=self.request.user, action_type='delete', entity_name='Client',
            entity_id=str(instance.id), description=f'Deleted client: {instance.company.name}',
            request=self.request,
        )
        instance.delete()

    @action(detail=False, methods=['get'])
    def stats(self, request):
        clients = Client.objects.all()
        total = clients.count()
        active = clients.filter(status='active').count()
        onboarding = clients.filter(status='onboarding').count()
        at_risk = clients.filter(status='at_risk').count()
        churned = clients.filter(status='churned').count()
        total_contract = float(clients.aggregate(v=Sum('contract_value'))['v'] or 0)
        avg_health = float(clients.aggregate(v=Avg('health_score'))['v'] or 0)

        by_tier = list(
            clients.values('tier')
            .annotate(count=Count('id'), total=Sum('contract_value'))
            .order_by('tier')
        )
        by_status = list(
            clients.values('status')
            .annotate(count=Count('id'))
            .order_by('status')
        )

        expiring_soon = clients.filter(
            contract_end__isnull=False,
            contract_end__lte=timezone.now().date() + timedelta(days=90),
            contract_end__gte=timezone.now().date(),
        ).count()

        return Response({
            'total': total,
            'active': active,
            'onboarding': onboarding,
            'at_risk': at_risk,
            'churned': churned,
            'total_contract_value': total_contract,
            'avg_health_score': round(avg_health, 1),
            'expiring_soon': expiring_soon,
            'by_tier': [{'tier': t['tier'], 'count': t['count'], 'total': float(t['total'] or 0)} for t in by_tier],
            'by_status': [{'status': s['status'], 'count': s['count']} for s in by_status],
        })
