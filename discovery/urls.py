from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DiscoveredBusinessViewSet, BuyingSignalViewSet, WebsiteAnalysisViewSet

router = DefaultRouter()
router.register(r'businesses', DiscoveredBusinessViewSet, basename='discovered-business')
router.register(r'signals', BuyingSignalViewSet, basename='buying-signal')
router.register(r'website-analyses', WebsiteAnalysisViewSet, basename='website-analysis')

urlpatterns = [
    path('', include(router.urls)),
]
