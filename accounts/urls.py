from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'users', views.UserViewSet, basename='users')
router.register(r'roles', views.RoleViewSet, basename='roles')
router.register(r'modules', views.ModuleViewSet, basename='modules')
router.register(r'user-groups', views.UserGroupViewSet, basename='user-groups')
router.register(r'agent-types', views.AgentTypeViewSet, basename='agent-types')
router.register(r'audit-logs', views.AuditLogViewSet, basename='audit-logs')

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('me/', views.me_view, name='me'),
    path('validate-token/', views.validate_token_view, name='validate-token'),
    path('authorized-modules/', views.get_user_authorized_modules, name='authorized-modules'),
    path('authorizations/', views.get_user_authorizations, name='authorizations'),
    path('system-authorizations/', views.get_all_system_authorizations, name='system-authorizations'),
    path('roles/<uuid:role_id>/authorizations/', views.update_role_authorizations, name='update-role-authorizations'),
    path('', include(router.urls)),
]
