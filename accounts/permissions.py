from rest_framework.permissions import SAFE_METHODS, BasePermission


def is_system_admin(user):
    if not (user and user.is_authenticated):
        return False
    return user.is_superuser or user.user_roles.filter(role__text_id='SystemAdmin', role__is_active=True).exists()


class IsSystemAdmin(BasePermission):
    message = 'Only a system administrator can do this.'

    def has_permission(self, request, view):
        return is_system_admin(request.user)


class IsSystemAdminOrReadOnly(IsSystemAdmin):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return super().has_permission(request, view)
