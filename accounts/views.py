from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, throttle_classes, action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django.db.models import Q, Count, F
from django.db.models.functions import TruncMonth, TruncDate
from django.utils import timezone
from datetime import timedelta

from .permissions import IsSystemAdmin, IsSystemAdminOrReadOnly
from .throttles import LoginThrottle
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
@throttle_classes([LoginThrottle])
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
    permission_classes = [IsSystemAdmin]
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

    @action(detail=True, methods=['post'])
    def reset_password(self, request, pk=None):
        user = self.get_object()
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        AuditLog.log(user=request.user, action_type='password_change', entity_name='User',
                     entity_id=user.id, description=f'Password reset for {user.email}', request=request)
        return Response({'success': True, 'message': 'Password reset successfully'})

    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        user = self.get_object()
        user.is_active = False
        user.save()
        AuditLog.log(user=request.user, action_type='update', entity_name='User',
                     entity_id=user.id, description=f'Deactivated user: {user.email}', request=request)
        return Response({'success': True, 'message': 'User deactivated'})

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        user = self.get_object()
        user.is_active = True
        user.save()
        AuditLog.log(user=request.user, action_type='update', entity_name='User',
                     entity_id=user.id, description=f'Activated user: {user.email}', request=request)
        return Response({'success': True, 'message': 'User activated'})

    @action(detail=False, methods=['get'])
    def stats(self, request):
        users = User.objects.all()
        total = users.count()
        active = users.filter(is_active=True).count()
        inactive = users.filter(is_active=False).count()
        never_logged_in = users.filter(last_login__isnull=True).count()

        users_with_roles = users.filter(user_roles__isnull=False).distinct().count()
        users_without_roles = total - users_with_roles
        multi_role_users = users.annotate(role_count=Count('user_roles')).filter(role_count__gt=1).count()

        role_distribution = list(
            Role.objects.annotate(member_count=Count('role_users'))
            .values('id', 'name', 'member_count')
            .order_by('-member_count')
        )
        for r in role_distribution:
            r['id'] = str(r['id'])

        reg_by_month = list(
            users.annotate(month=TruncMonth('date_joined'))
            .values('month')
            .annotate(count=Count('id'))
            .order_by('month')
        )
        for r in reg_by_month:
            r['month'] = r['month'].strftime('%Y-%m') if r['month'] else None

        now = timezone.now()
        recent_logins = list(
            AuditLog.objects.filter(action_type='login')
            .select_related('user')
            .order_by('-created_at')[:20]
            .values('id', 'user__email', 'user__first_name', 'user__last_name',
                    'ip_address', 'user_agent', 'created_at')
        )
        for r in recent_logins:
            r['id'] = str(r['id'])
            name = f"{r.pop('user__first_name', '')} {r.pop('user__last_name', '')}".strip()
            r['user_name'] = name or r.get('user__email', 'Unknown')
            r['user_email'] = r.pop('user__email', '')

        login_by_day = list(
            AuditLog.objects.filter(
                action_type='login',
                created_at__gte=now - timedelta(days=30)
            ).annotate(day=TruncDate('created_at'))
            .values('day')
            .annotate(count=Count('id'))
            .order_by('day')
        )
        for r in login_by_day:
            r['day'] = r['day'].strftime('%Y-%m-%d') if r['day'] else None

        logins_today = AuditLog.objects.filter(action_type='login', created_at__date=now.date()).count()
        logins_this_week = AuditLog.objects.filter(action_type='login', created_at__gte=now - timedelta(days=7)).count()

        inactive_users = list(
            users.filter(is_active=False).values('id', 'email', 'first_name', 'last_name', 'date_joined')[:10]
        )
        for u in inactive_users:
            u['id'] = str(u['id'])

        never_logged_users = list(
            users.filter(last_login__isnull=True).values('id', 'email', 'first_name', 'last_name', 'date_joined', 'is_active')[:10]
        )
        for u in never_logged_users:
            u['id'] = str(u['id'])

        no_role_users = list(
            users.filter(user_roles__isnull=True).values('id', 'email', 'first_name', 'last_name', 'is_active', 'date_joined')[:10]
        )
        for u in no_role_users:
            u['id'] = str(u['id'])

        return Response({
            'success': True,
            'data': {
                'total': total,
                'active': active,
                'inactive': inactive,
                'never_logged_in': never_logged_in,
                'users_with_roles': users_with_roles,
                'users_without_roles': users_without_roles,
                'multi_role_users': multi_role_users,
                'logins_today': logins_today,
                'logins_this_week': logins_this_week,
                'role_distribution': role_distribution,
                'registration_by_month': reg_by_month,
                'recent_logins': recent_logins,
                'login_by_day': login_by_day,
                'inactive_users': inactive_users,
                'never_logged_users': never_logged_users,
                'no_role_users': no_role_users,
            }
        })


# --- Roles ---

class RoleViewSet(viewsets.ModelViewSet):
    queryset = Role.objects.all()
    permission_classes = [IsSystemAdmin]
    search_fields = ['name', 'text_id']

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return RoleDetailSerializer
        return RoleSerializer

    def perform_create(self, serializer):
        role = serializer.save(created_by=self.request.user)
        AuditLog.log(user=self.request.user, action_type='create', entity_name='Role',
                     entity_id=role.id, description=f'Created role: {role.name}', request=self.request)

    def perform_update(self, serializer):
        role = serializer.save(updated_by=self.request.user)
        AuditLog.log(user=self.request.user, action_type='update', entity_name='Role',
                     entity_id=role.id, description=f'Updated role: {role.name}', request=self.request)

    def perform_destroy(self, instance):
        AuditLog.log(user=self.request.user, action_type='delete', entity_name='Role',
                     entity_id=instance.id, description=f'Deleted role: {instance.name}', request=self.request)
        instance.delete()

    @action(detail=True, methods=['post'])
    def add_member(self, request, pk=None):
        role = self.get_object()
        user_id = request.data.get('user_id')
        if not user_id:
            return Response({'error': 'user_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        UserRole.objects.get_or_create(user_id=user_id, role=role)
        AuditLog.log(user=request.user, action_type='role_change', entity_name='Role',
                     entity_id=role.id, description=f'Added member to role: {role.name}', request=request)
        return Response({'success': True, 'message': 'Member added', 'data': RoleDetailSerializer(role).data})

    @action(detail=True, methods=['post'])
    def remove_member(self, request, pk=None):
        role = self.get_object()
        user_id = request.data.get('user_id')
        UserRole.objects.filter(user_id=user_id, role=role).delete()
        AuditLog.log(user=request.user, action_type='role_change', entity_name='Role',
                     entity_id=role.id, description=f'Removed member from role: {role.name}', request=request)
        return Response({'success': True, 'message': 'Member removed', 'data': RoleDetailSerializer(role).data})


# --- Modules ---

class ModuleViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSystemAdminOrReadOnly]
    search_fields = ['name', 'text_id']
    pagination_class = None

    def get_queryset(self):
        return Module.objects.all().order_by('order_no')

    def get_serializer_class(self):
        if self.action == 'tree':
            return ModuleSerializer
        return ModuleFlatSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)

    @action(detail=False, methods=['get'])
    def tree(self, request):
        queryset = Module.objects.filter(parent__isnull=True, is_active=True).order_by('order_no')
        serializer = ModuleSerializer(queryset, many=True)
        return Response({'success': True, 'data': serializer.data})

    @action(detail=False, methods=['get'])
    def flat(self, request):
        queryset = Module.objects.filter(is_active=True).order_by('order_no')
        serializer = ModuleFlatSerializer(queryset, many=True)
        return Response({'success': True, 'data': serializer.data})


# --- RBAC Authorizations ---

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_authorized_modules(request):
    user = request.user
    role_ids = UserRole.objects.filter(user=user).values_list('role_id', flat=True)
    authorized_subjects = ModuleRoleAuthorization.objects.filter(
        role_id__in=role_ids, is_granted=True
    ).values_list('subject', flat=True).distinct()
    modules = Module.objects.filter(
        Q(text_id__in=authorized_subjects) | Q(parent__text_id__in=authorized_subjects),
        is_active=True
    ).order_by('order_no')
    root_modules = [m for m in modules if m.parent_id is None]
    serializer = ModuleSerializer(root_modules, many=True)
    return Response({'success': True, 'data': serializer.data})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_authorizations(request):
    user = request.user
    role_ids = UserRole.objects.filter(user=user).values_list('role_id', flat=True)
    authorizations = ModuleRoleAuthorization.objects.filter(
        role_id__in=role_ids, is_granted=True
    ).select_related('role')
    serializer = ModuleRoleAuthorizationSerializer(authorizations, many=True)
    return Response({'success': True, 'data': serializer.data})


@api_view(['GET'])
@permission_classes([IsSystemAdmin])
def get_all_system_authorizations(request):
    role_id = request.query_params.get('role_id')
    if not role_id:
        authorizations = ModuleRoleAuthorization.objects.all()
        serializer = ModuleRoleAuthorizationSerializer(authorizations, many=True)
        return Response({'success': True, 'data': serializer.data})

    auths = ModuleRoleAuthorization.objects.filter(role_id=role_id)
    auth_map = {a.subject: a for a in auths}

    modules = Module.objects.filter(is_active=True).order_by('order_no')

    def build_node(mod):
        auth = auth_map.get(mod.text_id)
        return {
            'id': str(mod.id),
            'name': mod.name,
            'text_id': mod.text_id,
            'parent_id': str(mod.parent_id) if mod.parent_id else None,
            'order_no': mod.order_no,
            'is_active': mod.is_active,
            'is_granted': auth.is_granted if auth else False,
            'scopes': auth.scopes if auth else [],
            'actions': '',
            'children': [],
        }

    node_map = {}
    for mod in modules:
        node_map[mod.text_id] = (build_node(mod), mod.parent_id)

    tree = []
    parent_id_to_text_id = {str(mod.id): mod.text_id for mod in modules}

    for text_id, (node, parent_id) in node_map.items():
        if parent_id is None:
            tree.append(node)
        else:
            parent_text_id = parent_id_to_text_id.get(str(parent_id))
            if parent_text_id and parent_text_id in node_map:
                node_map[parent_text_id][0]['children'].append(node)
            else:
                tree.append(node)

    return Response({'success': True, 'data': tree})


@api_view(['PATCH'])
@permission_classes([IsSystemAdmin])
def update_role_authorizations(request, role_id):
    data = request.data
    if 'text_id' in data:
        subject = data.get('text_id')
        scopes = data.get('scopes')
        is_granted = data.get('is_granted')
        updates = {}
        if scopes is not None:
            updates['scopes'] = scopes
        if is_granted is not None:
            updates['is_granted'] = is_granted
        obj, _ = ModuleRoleAuthorization.objects.update_or_create(
            subject=subject, role_id=role_id,
            defaults=updates
        )
        return Response({'success': True, 'message': 'Authorization updated', 'data': ModuleRoleAuthorizationSerializer(obj).data})

    authorizations_data = data.get('authorizations', [])
    results = []
    for auth_data in authorizations_data:
        subject = auth_data.get('subject')
        scopes = auth_data.get('scopes', [])
        actions = auth_data.get('actions', [])
        is_granted = auth_data.get('is_granted', True)
        obj, _ = ModuleRoleAuthorization.objects.update_or_create(
            subject=subject, role_id=role_id,
            defaults={'scopes': scopes, 'actions': actions, 'is_granted': is_granted}
        )
        results.append(ModuleRoleAuthorizationSerializer(obj).data)
    return Response({'success': True, 'data': results})


# --- User Groups ---

class UserGroupViewSet(viewsets.ModelViewSet):
    queryset = UserGroup.objects.all()
    permission_classes = [IsAuthenticated]
    search_fields = ['name', 'text_id']

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return UserGroupDetailSerializer
        return UserGroupSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'])
    def add_member(self, request, pk=None):
        group = self.get_object()
        user_id = request.data.get('user_id')
        group.members.add(user_id)
        return Response({'success': True, 'message': 'Member added'})

    @action(detail=True, methods=['post'])
    def remove_member(self, request, pk=None):
        group = self.get_object()
        user_id = request.data.get('user_id')
        group.members.remove(user_id)
        return Response({'success': True, 'message': 'Member removed'})


# --- Agent Types & Permissions ---

class AgentTypeViewSet(viewsets.ModelViewSet):
    queryset = AgentType.objects.all()
    permission_classes = [IsAuthenticated]
    search_fields = ['name', 'text_id']

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return AgentTypeSerializer
        return AgentTypeListSerializer

    @action(detail=True, methods=['post'])
    def assign_role(self, request, pk=None):
        agent_type = self.get_object()
        role_id = request.data.get('role_id')
        if not role_id:
            return Response({'error': 'role_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        AgentRole.objects.get_or_create(agent_type=agent_type, role_id=role_id)
        return Response({'success': True, 'message': 'Role assigned to agent', 'data': AgentTypeSerializer(agent_type).data})

    @action(detail=True, methods=['post'])
    def remove_role(self, request, pk=None):
        agent_type = self.get_object()
        role_id = request.data.get('role_id')
        AgentRole.objects.filter(agent_type=agent_type, role_id=role_id).delete()
        return Response({'success': True, 'message': 'Role removed from agent', 'data': AgentTypeSerializer(agent_type).data})

    @action(detail=True, methods=['post'])
    def add_permission(self, request, pk=None):
        agent_type = self.get_object()
        serializer = AgentPermissionSerializer(data={**request.data, 'agent_type': str(agent_type.id)})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'success': True, 'message': 'Permission added', 'data': AgentTypeSerializer(agent_type).data})

    @action(detail=True, methods=['post'])
    def remove_permission(self, request, pk=None):
        permission_id = request.data.get('permission_id')
        AgentPermission.objects.filter(id=permission_id, agent_type_id=pk).delete()
        agent_type = self.get_object()
        return Response({'success': True, 'message': 'Permission removed', 'data': AgentTypeSerializer(agent_type).data})


# --- Audit Logs ---

class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related('user').all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ['action_type', 'entity_name', 'description', 'user__email']
    filterset_fields = ['action_type', 'entity_name']

    def get_queryset(self):
        qs = super().get_queryset()
        action_type = self.request.query_params.get('action_type')
        entity_name = self.request.query_params.get('entity_name')
        user_id = self.request.query_params.get('user_id')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if action_type:
            qs = qs.filter(action_type=action_type)
        if entity_name:
            qs = qs.filter(entity_name__icontains=entity_name)
        if user_id:
            qs = qs.filter(user_id=user_id)
        if date_from:
            qs = qs.filter(created_at__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__lte=date_to)
        return qs

    @action(detail=False, methods=['get'])
    def stats(self, request):
        now = timezone.now()
        today = now.date()
        total = AuditLog.objects.count()
        today_count = AuditLog.objects.filter(created_at__date=today).count()
        week_count = AuditLog.objects.filter(created_at__gte=today - timedelta(days=7)).count()
        month_count = AuditLog.objects.filter(created_at__gte=today - timedelta(days=30)).count()
        by_action = list(AuditLog.objects.values('action_type').annotate(count=Count('id')).order_by('-count'))
        by_entity = list(AuditLog.objects.values('entity_name').annotate(count=Count('id')).order_by('-count')[:10])

        activity_by_day = list(
            AuditLog.objects.filter(created_at__gte=now - timedelta(days=30))
            .annotate(day=TruncDate('created_at'))
            .values('day')
            .annotate(count=Count('id'))
            .order_by('day')
        )
        for r in activity_by_day:
            r['day'] = r['day'].strftime('%Y-%m-%d') if r['day'] else None

        top_users = list(
            AuditLog.objects.filter(user__isnull=False)
            .values('user__email', 'user__first_name', 'user__last_name')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )
        for u in top_users:
            name = f"{u.pop('user__first_name', '')} {u.pop('user__last_name', '')}".strip()
            u['user_name'] = name or u.get('user__email', 'Unknown')
            u['user_email'] = u.pop('user__email', '')

        unique_users = AuditLog.objects.filter(user__isnull=False).values('user').distinct().count()
        unique_entities = AuditLog.objects.values('entity_name').distinct().count()

        return Response({
            'success': True,
            'data': {
                'total': total,
                'today': today_count,
                'this_week': week_count,
                'this_month': month_count,
                'unique_users': unique_users,
                'unique_entities': unique_entities,
                'by_action': by_action,
                'by_entity': by_entity,
                'activity_by_day': activity_by_day,
                'top_users': top_users,
            }
        })
