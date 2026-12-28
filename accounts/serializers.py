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


