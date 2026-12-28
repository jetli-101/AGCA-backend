from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework_simplejwt.tokens import RefreshToken
from django.db.models import Q, Count, F
from django.db.models.functions import TruncMonth, TruncDate
from django.utils import timezone
from datetime import timedelta

from .models import (
    User, Role, UserRole, Module, ModuleType,
    ModuleRoleAuthorization, UserGroup, AgentType, AgentRole, AgentPermission,
    AuditLog,
)
from .serializers import (
    LoginSerializer, CreateUserSerializer, UserSerializer, UserUpdateSerializer,
    ChangePasswordSerializer, RoleSerializer, RoleDetailSerializer,
    ModuleSerializer, ModuleFlatSerializer, ModuleTypeSerializer,
    ModuleRoleAuthorizationSerializer, UserGroupSerializer, UserGroupDetailSerializer,
    AgentTypeSerializer, AgentTypeListSerializer, AgentPermissionSerializer, AgentRoleSerializer,
    AuditLogSerializer,
)


# --- Auth ---

@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.validated_data['user']
    refresh = RefreshToken.for_user(user)
    AuditLog.log(user=user, action_type='login', entity_name='User',
                 entity_id=user.id, description=f'User logged in: {user.email}', request=request)
    return Response({
        'success': True,
        'message': 'Login successful',
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'user': UserSerializer(user).data,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me_view(request):
    return Response(UserSerializer(request.user).data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def validate_token_view(request):
    return Response({'success': True, 'user': UserSerializer(request.user).data})


# --- Users (admin-managed, no self-registration) ---

