from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import (
    User, Role, UserRole, Module, ModuleType,
    ModuleRoleAuthorization, UserGroup, AgentType, AgentRole, AgentPermission,
    AuditLog,
)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = authenticate(username=data['email'], password=data['password'])
        if not user:
            raise serializers.ValidationError('Invalid email or password.')
        if not user.is_active:
            raise serializers.ValidationError('Account is deactivated.')
        data['user'] = user
        return data


class CreateUserSerializer(serializers.ModelSerializer):
    """Admin-only user creation — no self-registration."""
    password = serializers.CharField(write_only=True, min_length=6)
    role_ids = serializers.ListField(child=serializers.UUIDField(), required=False, write_only=True)

    class Meta:
        model = User
        fields = ['id', 'email', 'username', 'first_name', 'last_name', 'phone', 'password', 'is_active', 'role_ids']
        read_only_fields = ['id']

    def create(self, validated_data):
        role_ids = validated_data.pop('role_ids', [])
        password = validated_data.pop('password')
        user = User.objects.create_user(password=password, **validated_data)
        for role_id in role_ids:
            UserRole.objects.create(user=user, role_id=role_id)
        return user


class UserSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = [
            'id', 'email', 'username', 'first_name', 'last_name', 'phone',
            'is_active', 'full_name', 'roles', 'date_joined', 'last_login',
        ]

    def get_roles(self, obj):
        return [
            {'id': str(ur.role.id), 'name': ur.role.name, 'text_id': ur.role.text_id}
            for ur in obj.user_roles.select_related('role').all()
        ]


class UserUpdateSerializer(serializers.ModelSerializer):
    role_ids = serializers.ListField(child=serializers.UUIDField(), required=False, write_only=True)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'phone', 'is_active', 'role_ids']

    def update(self, instance, validated_data):
        role_ids = validated_data.pop('role_ids', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if role_ids is not None:
            UserRole.objects.filter(user=instance).delete()
            for role_id in role_ids:
                UserRole.objects.create(user=instance, role_id=role_id)
        return instance


class ChangePasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(write_only=True, min_length=6)


# --- Roles ---

class RoleSerializer(serializers.ModelSerializer):
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ['id', 'name', 'text_id', 'description', 'is_active', 'member_count', 'created_at', 'updated_at']

    def get_member_count(self, obj):
        return obj.role_users.count()


class RoleDetailSerializer(serializers.ModelSerializer):
    members = serializers.SerializerMethodField()
    authorizations = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ['id', 'name', 'text_id', 'description', 'is_active', 'members', 'authorizations', 'created_at', 'updated_at']

    def get_members(self, obj):
        return [
            {
                'id': str(ur.user.id),
                'email': ur.user.email,
                'first_name': ur.user.first_name,
                'last_name': ur.user.last_name,
                'full_name': ur.user.full_name,
            }
            for ur in obj.role_users.select_related('user').all()
        ]

    def get_authorizations(self, obj):
        return ModuleRoleAuthorizationSerializer(obj.authorizations.all(), many=True).data


# --- Modules ---

class ModuleTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModuleType
        fields = ['id', 'text_id']


class ModuleSerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()
    module_type_name = serializers.CharField(source='module_type.text_id', read_only=True)

    class Meta:
        model = Module
        fields = [
            'id', 'name', 'text_id', 'description', 'header', 'is_active',
            'module_type', 'module_type_name', 'parent', 'url_path', 'icon',
            'order_no', 'is_non_module', 'children',
        ]

    def get_children(self, obj):
        children = obj.children.filter(is_active=True).order_by('order_no')
        return ModuleSerializer(children, many=True).data


class ModuleFlatSerializer(serializers.ModelSerializer):
    module_type_name = serializers.CharField(source='module_type.text_id', read_only=True)

    class Meta:
        model = Module
        fields = [
            'id', 'name', 'text_id', 'description', 'header', 'is_active',
            'module_type', 'module_type_name', 'parent', 'url_path', 'icon',
            'order_no', 'is_non_module',
        ]


class ModuleRoleAuthorizationSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source='role.name', read_only=True)

    class Meta:
        model = ModuleRoleAuthorization
        fields = ['id', 'subject', 'role', 'role_name', 'scopes', 'actions', 'is_granted']


# --- User Groups ---

class UserGroupSerializer(serializers.ModelSerializer):
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = UserGroup
        fields = ['id', 'name', 'text_id', 'description', 'is_active', 'member_count', 'created_at', 'updated_at']

    def get_member_count(self, obj):
        return obj.members.count()


class UserGroupDetailSerializer(serializers.ModelSerializer):
    members = serializers.SerializerMethodField()
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = UserGroup
        fields = ['id', 'name', 'text_id', 'description', 'is_active', 'members', 'member_count', 'created_at', 'updated_at']

    def get_members(self, obj):
        return [
            {'id': str(u.id), 'email': u.email, 'first_name': u.first_name, 'last_name': u.last_name, 'full_name': u.full_name}
            for u in obj.members.all()
        ]

    def get_member_count(self, obj):
        return obj.members.count()


