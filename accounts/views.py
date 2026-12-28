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

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by('-date_joined')
    permission_classes = [IsAuthenticated]
    filterset_fields = ['is_active']
    search_fields = ['email', 'first_name', 'last_name', 'username']
    ordering_fields = ['email', 'date_joined', 'first_name']

    def get_serializer_class(self):
        if self.action == 'create':
            return CreateUserSerializer
        if self.action in ['update', 'partial_update']:
            return UserUpdateSerializer
        return UserSerializer

    def perform_create(self, serializer):
        user = serializer.save()
        AuditLog.log(user=self.request.user, action_type='create', entity_name='User',
                     entity_id=user.id, description=f'Created user: {user.email}', request=self.request)

    def perform_update(self, serializer):
        user = serializer.save()
        AuditLog.log(user=self.request.user, action_type='update', entity_name='User',
                     entity_id=user.id, description=f'Updated user: {user.email}', request=self.request)

    @action(detail=True, methods=['post'])
    def assign_role(self, request, pk=None):
        user = self.get_object()
        role_id = request.data.get('role_id')
        if not role_id:
            return Response({'error': 'role_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            role = Role.objects.get(id=role_id)
        except Role.DoesNotExist:
            return Response({'error': 'Role not found'}, status=status.HTTP_404_NOT_FOUND)
        UserRole.objects.get_or_create(user=user, role=role)
        AuditLog.log(user=request.user, action_type='role_change', entity_name='User',
                     entity_id=user.id, description=f'Assigned role {role.name} to {user.email}', request=request)
        return Response({'success': True, 'message': f'Role {role.name} assigned', 'data': UserSerializer(user).data})

    @action(detail=True, methods=['post'])
    def remove_role(self, request, pk=None):
        user = self.get_object()
        role_id = request.data.get('role_id')
        UserRole.objects.filter(user=user, role_id=role_id).delete()
        AuditLog.log(user=request.user, action_type='role_change', entity_name='User',
                     entity_id=user.id, description=f'Removed role from {user.email}', request=request)
        return Response({'success': True, 'message': 'Role removed', 'data': UserSerializer(user).data})

