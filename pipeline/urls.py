from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PipelineStageViewSet, DealViewSet, DealActivityViewSet

router = DefaultRouter()
router.register(r'stages', PipelineStageViewSet)
router.register(r'deals', DealViewSet)
router.register(r'activities', DealActivityViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
