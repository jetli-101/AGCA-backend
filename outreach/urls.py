from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import EmailTemplateViewSet, CampaignViewSet, OutreachMessageViewSet, FollowUpViewSet, ProposalViewSet

router = DefaultRouter()
router.register(r'templates', EmailTemplateViewSet)
router.register(r'campaigns', CampaignViewSet)
router.register(r'messages', OutreachMessageViewSet)
router.register(r'follow-ups', FollowUpViewSet)
router.register(r'proposals', ProposalViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
