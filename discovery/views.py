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


class DiscoveredBusinessViewSet(viewsets.ModelViewSet):
    queryset = DiscoveredBusiness.objects.select_related('created_by', 'company')
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return DiscoveredBusinessCreateUpdateSerializer
        if self.action == 'retrieve':
            return DiscoveredBusinessDetailSerializer
        return DiscoveredBusinessListSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        country = self.request.query_params.get('country')
        if country:
            qs = qs.filter(country__icontains=country)
        industry = self.request.query_params.get('industry')
        if industry:
            qs = qs.filter(industry__icontains=industry)
        status = self.request.query_params.get('status')
        if status:
            qs = qs.filter(status=status)
        min_score = self.request.query_params.get('min_score')
        if min_score:
            qs = qs.filter(opportunity_score__gte=int(min_score))
        return qs

    def perform_create(self, serializer):
        biz = serializer.save(created_by=self.request.user)
        AuditLog.log(
            user=self.request.user, action_type='create', entity_name='DiscoveredBusiness',
            entity_id=str(biz.id), description=f'Discovered business: {biz.name}',
            request=self.request,
        )

    def perform_destroy(self, instance):
        AuditLog.log(
            user=self.request.user, action_type='delete', entity_name='DiscoveredBusiness',
            entity_id=str(instance.id), description=f'Deleted discovery: {instance.name}',
            request=self.request,
        )
        instance.delete()

    @action(detail=False, methods=['get'])
    def stats(self, request):
        businesses = DiscoveredBusiness.objects.all()
        total = businesses.count()
        new = businesses.filter(status='new').count()
        qualified = businesses.filter(status='qualified').count()
        converted = businesses.filter(status='converted').count()
        avg_score = businesses.aggregate(avg=Avg('opportunity_score'))['avg'] or 0

        by_country = list(
            businesses.values('country')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )
        by_industry = list(
            businesses.values('industry')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )
        by_status = list(
            businesses.values('status')
            .annotate(count=Count('id'))
            .order_by('status')
        )

        no_website = businesses.filter(has_website=False).count()
        poor_website = businesses.filter(website_quality='poor').count()
        social_only = businesses.filter(social_media_only=True).count()

        total_signals = BuyingSignal.objects.count()
        high_confidence = BuyingSignal.objects.filter(confidence='high').count()

        return Response({
            'total': total,
            'new': new,
            'qualified': qualified,
            'converted': converted,
            'avg_opportunity_score': round(avg_score, 1),
            'no_website': no_website,
            'poor_website': poor_website,
            'social_only': social_only,
            'total_signals': total_signals,
            'high_confidence_signals': high_confidence,
            'by_country': [{'country': c['country'], 'count': c['count']} for c in by_country],
            'by_industry': [{'industry': i['industry'], 'count': i['count']} for i in by_industry],
            'by_status': [{'status': s['status'], 'count': s['count']} for s in by_status],
        })


class BuyingSignalViewSet(viewsets.ModelViewSet):
    queryset = BuyingSignal.objects.select_related('business')
    serializer_class = BuyingSignalSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        business_id = self.request.query_params.get('business')
        if business_id:
            qs = qs.filter(business_id=business_id)
        signal_type = self.request.query_params.get('signal_type')
        if signal_type:
            qs = qs.filter(signal_type=signal_type)
        return qs


class WebsiteAnalysisViewSet(viewsets.ModelViewSet):
    queryset = WebsiteAnalysis.objects.select_related('business')
    serializer_class = WebsiteAnalysisSerializer
    permission_classes = [IsAuthenticated]
