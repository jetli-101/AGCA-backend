from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from accounts.throttles import LoginThrottle
from agents.views_webhooks import at_voice_callback, at_voice_event, at_sms_callback

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/accounts/token/', TokenObtainPairView.as_view(throttle_classes=[LoginThrottle]), name='token_obtain_pair'),
    path('api/accounts/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/accounts/', include('accounts.urls')),
    path('api/leads/', include('leads.urls')),
    path('api/pipeline/', include('pipeline.urls')),
    path('api/agents/', include('agents.urls')),
    path('api/outreach/', include('outreach.urls')),
    path('api/analytics/', include('analytics.urls')),
    path('api/competitors/', include('competitors.urls')),
    path('api/discovery/', include('discovery.urls')),

    # Africa's Talking webhooks
    path('webhooks/voice/callback/', at_voice_callback, name='at-voice-callback'),
    path('webhooks/voice/event/', at_voice_event, name='at-voice-event'),
    path('webhooks/sms/callback/', at_sms_callback, name='at-sms-callback'),
]
