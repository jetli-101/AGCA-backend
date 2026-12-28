from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = 'Reset accounts tables and migration state for fresh UUID-based schema'

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM django_migrations WHERE app='accounts';")
            self.stdout.write(self.style.SUCCESS('Cleared accounts migration records'))

            tables_to_drop = [
                'agent_permissions', 'agent_roles', 'user_roles',
                'module_role_authorizations', 'user_group_members', 'user_groups',
                'modules', 'module_types', 'roles',
                'accounts_user_groups', 'accounts_user_user_permissions',
                'accounts_user',
            ]
            for table in tables_to_drop:
                try:
                    cursor.execute(f'DROP TABLE IF EXISTS "{table}" CASCADE;')
                    self.stdout.write(f'  Dropped {table}')
                except Exception as e:
                    self.stdout.write(f'  Skipped {table}: {e}')

        self.stdout.write(self.style.SUCCESS('Done. Now run: python manage.py migrate && python manage.py seed_rbac'))
