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

        messages = OutreachMessage.objects.all()
        total_sent = messages.filter(status__in=['sent', 'delivered', 'opened', 'replied']).count()
        total_opened = messages.filter(status__in=['opened', 'replied']).count()
        total_replied = messages.filter(status='replied').count()
        total_bounced = messages.filter(status='bounced').count()

        open_rate = round((total_opened / total_sent * 100), 1) if total_sent > 0 else 0
        reply_rate = round((total_replied / total_sent * 100), 1) if total_sent > 0 else 0

        by_type = list(
            campaigns.values('campaign_type')
            .annotate(count=Count('id'))
            .order_by('campaign_type')
        )

        by_status = list(
            campaigns.values('status')
            .annotate(count=Count('id'))
            .order_by('status')
        )

        by_channel = list(
            messages.values('channel')
            .annotate(count=Count('id'))
            .order_by('channel')
        )

        return Response({
            'total_campaigns': total,
            'active': active,
            'draft': draft,
            'completed': completed,
            'total_sent': total_sent,
            'total_opened': total_opened,
            'total_replied': total_replied,
            'total_bounced': total_bounced,
            'open_rate': open_rate,
            'reply_rate': reply_rate,
            'by_type': [{'type': t['campaign_type'], 'count': t['count']} for t in by_type],
            'by_status': [{'status': s['status'], 'count': s['count']} for s in by_status],
            'by_channel': [{'channel': c['channel'], 'count': c['count']} for c in by_channel],
        })


class OutreachMessageViewSet(viewsets.ModelViewSet):
    queryset = OutreachMessage.objects.select_related('campaign', 'lead', 'company', 'sent_by')
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ('create',):
            return OutreachMessageCreateSerializer
        return OutreachMessageListSerializer

    def perform_create(self, serializer):
        msg = serializer.save(sent_by=self.request.user)
        AuditLog.log(
            user=self.request.user, action_type='create', entity_name='OutreachMessage',
            entity_id=str(msg.id), description=f'Created outreach message: {msg.subject}',
            request=self.request,
        )

    @action(detail=True, methods=['post'])
    def mark_sent(self, request, pk=None):
        msg = self.get_object()
        msg.status = 'sent'
        msg.sent_at = timezone.now()
        msg.sent_by = request.user
        msg.save()
        return Response(OutreachMessageListSerializer(msg).data)

    def perform_destroy(self, instance):
        AuditLog.log(
            user=self.request.user, action_type='delete', entity_name='OutreachMessage',
            entity_id=str(instance.id), description=f'Deleted outreach message: {instance.subject}',
            request=self.request,
        )
        instance.delete()


class FollowUpViewSet(viewsets.ModelViewSet):
    queryset = FollowUp.objects.select_related('lead', 'company', 'assigned_to', 'created_by')
    serializer_class = FollowUpSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        fu = serializer.save(created_by=self.request.user)
        AuditLog.log(
            user=self.request.user, action_type='create', entity_name='FollowUp',
            entity_id=str(fu.id), description=f'Created follow-up: {fu.subject}',
            request=self.request,
        )

    def perform_destroy(self, instance):
        AuditLog.log(
            user=self.request.user, action_type='delete', entity_name='FollowUp',
            entity_id=str(instance.id), description=f'Deleted follow-up: {instance.subject}',
            request=self.request,
        )
        instance.delete()

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        fu = self.get_object()
        fu.status = 'completed'
        fu.completed_at = timezone.now()
        fu.save()
        return Response(FollowUpSerializer(fu).data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        fups = FollowUp.objects.all()
        total = fups.count()
        pending = fups.filter(status='pending').count()
        completed = fups.filter(status='completed').count()
        overdue = fups.filter(status='pending', due_date__lt=timezone.now()).count()

        by_type = list(
            fups.values('follow_up_type')
            .annotate(count=Count('id'))
            .order_by('follow_up_type')
        )

        return Response({
            'total': total,
            'pending': pending,
            'completed': completed,
            'overdue': overdue,
            'by_type': [{'type': t['follow_up_type'], 'count': t['count']} for t in by_type],
        })


class ProposalViewSet(viewsets.ModelViewSet):
    queryset = Proposal.objects.select_related('lead', 'company', 'client', 'created_by', 'updated_by', 'approved_by')
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return ProposalCreateUpdateSerializer
        if self.action == 'retrieve':
            return ProposalDetailSerializer
        return ProposalListSerializer

    def perform_create(self, serializer):
        proposal = serializer.save(created_by=self.request.user, updated_by=self.request.user)
        AuditLog.log(
            user=self.request.user, action_type='create', entity_name='Proposal',
            entity_id=str(proposal.id), description=f'Created proposal: {proposal.title}',
            request=self.request,
        )

    def perform_update(self, serializer):
        proposal = serializer.save(updated_by=self.request.user)
        AuditLog.log(
            user=self.request.user, action_type='update', entity_name='Proposal',
            entity_id=str(proposal.id), description=f'Updated proposal: {proposal.title}',
            request=self.request,
        )

    def perform_destroy(self, instance):
        AuditLog.log(
            user=self.request.user, action_type='delete', entity_name='Proposal',
            entity_id=str(instance.id), description=f'Deleted proposal: {instance.title}',
            request=self.request,
        )
        instance.delete()

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        proposal = self.get_object()
        proposal.status = 'approved'
        proposal.approved_by = request.user
        proposal.save()
        AuditLog.log(
            user=request.user, action_type='update', entity_name='Proposal',
            entity_id=str(proposal.id), description=f'Approved proposal: {proposal.title}',
            request=request,
        )
        return Response(ProposalListSerializer(proposal).data)

    @action(detail=True, methods=['post'])
    def send(self, request, pk=None):
        proposal = self.get_object()
        proposal.status = 'sent'
        proposal.sent_at = timezone.now()
        proposal.save()
        return Response(ProposalListSerializer(proposal).data)

    @action(detail=True, methods=['post'])
    def mark_accepted(self, request, pk=None):
        proposal = self.get_object()
        proposal.status = 'accepted'
        proposal.accepted_at = timezone.now()
        proposal.save()
        return Response(ProposalListSerializer(proposal).data)

    @action(detail=True, methods=['post'])
    def mark_rejected(self, request, pk=None):
        proposal = self.get_object()
        proposal.status = 'rejected'
        proposal.rejected_at = timezone.now()
        proposal.save()
        return Response(ProposalListSerializer(proposal).data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        proposals = Proposal.objects.all()
        total = proposals.count()
        draft = proposals.filter(status='draft').count()
        pending = proposals.filter(status='pending_review').count()
        approved = proposals.filter(status='approved').count()
        sent = proposals.filter(status='sent').count()
        accepted = proposals.filter(status='accepted').count()
        rejected = proposals.filter(status='rejected').count()
        total_value = float(proposals.filter(estimated_value__isnull=False).aggregate(v=Sum('estimated_value'))['v'] or 0)
        accepted_value = float(proposals.filter(status='accepted', estimated_value__isnull=False).aggregate(v=Sum('estimated_value'))['v'] or 0)

        by_type = list(
            proposals.values('proposal_type')
            .annotate(count=Count('id'))
            .order_by('proposal_type')
        )

        return Response({
            'total': total,
            'draft': draft,
            'pending_review': pending,
            'approved': approved,
            'sent': sent,
            'accepted': accepted,
            'rejected': rejected,
            'total_value': total_value,
            'accepted_value': accepted_value,
            'by_type': [{'type': t['proposal_type'], 'count': t['count']} for t in by_type],
        })
