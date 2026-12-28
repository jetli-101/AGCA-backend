from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import LeadViewSet, LeadSourceViewSet, LeadTagViewSet, CompanyViewSet, ClientViewSet

router = DefaultRouter()
router.register(r'leads', LeadViewSet, basename='lead')
router.register(r'sources', LeadSourceViewSet, basename='lead-source')
router.register(r'tags', LeadTagViewSet, basename='lead-tag')
router.register(r'companies', CompanyViewSet, basename='company')
router.register(r'clients', ClientViewSet, basename='client')

urlpatterns = [
    path('', include(router.urls)),
]
