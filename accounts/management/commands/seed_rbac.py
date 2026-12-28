from django.core.management.base import BaseCommand
from accounts.models import (
    ModuleType, Module, Role, ModuleRoleAuthorization,
    User, UserRole, AgentType, AgentPermission, AgentRole,
)


class Command(BaseCommand):
    help = 'Seed RBAC data: module types, modules, roles, authorizations, agent types and permissions'

    def handle(self, *args, **options):
        self.seed_module_types()
        self.seed_modules()
        self.seed_roles()
        self.seed_role_authorizations()
        self.seed_agent_types()
        self.seed_agent_permissions()
        self.seed_admin_user()
        self.stdout.write(self.style.SUCCESS('RBAC seed complete.'))

    def seed_module_types(self):
        types = ['General', 'Configuration', 'Intelligence', 'Operations']
        for t in types:
            ModuleType.objects.get_or_create(text_id=t)
        self.stdout.write(f'  Module types: {len(types)}')

    def seed_modules(self):
        general = ModuleType.objects.get(text_id='General')
        config = ModuleType.objects.get(text_id='Configuration')
        intel = ModuleType.objects.get(text_id='Intelligence')
        ops = ModuleType.objects.get(text_id='Operations')

        # Parent modules (expandable containers, no url_path)
        parents = [
            {"name": "Discovery", "text_id": "discovery", "header": "Workspace", "module_type": general, "icon": "IconSearch", "order_no": 2},
            {"name": "Lead Management", "text_id": "lead_management", "header": "Workspace", "module_type": general, "icon": "IconTargetArrow", "order_no": 4},
            {"name": "Website Analysis", "text_id": "website_analysis", "header": "Intelligence", "module_type": intel, "icon": "IconDeviceDesktopAnalytics", "order_no": 10},
            {"name": "Market Intelligence", "text_id": "market_intelligence", "header": "Intelligence", "module_type": intel, "icon": "IconRadar", "order_no": 13},
            {"name": "Outreach", "text_id": "outreach", "header": "Sales", "module_type": general, "icon": "IconSend", "order_no": 21},
            {"name": "AI Agents", "text_id": "ai_agents", "header": "Autonomous Operations", "module_type": ops, "icon": "IconRobot", "order_no": 30},
            {"name": "Task Management", "text_id": "task_management", "header": "Autonomous Operations", "module_type": ops, "icon": "IconListCheck", "order_no": 33},
            {"name": "System Health", "text_id": "system_health", "header": "Autonomous Operations", "module_type": ops, "icon": "IconHeartRateMonitor", "order_no": 35},
            {"name": "Voice & Calls", "text_id": "voice_calls", "header": "Communications", "module_type": general, "icon": "IconPhoneCall", "order_no": 40},
            {"name": "Performance", "text_id": "performance_analytics", "header": "Analytics", "module_type": general, "icon": "IconTrendingUp", "order_no": 51},
            {"name": "Users", "text_id": "users_management", "header": "System", "module_type": config, "icon": "IconUsersGroup", "order_no": 60},
            {"name": "Access Control", "text_id": "access_control", "header": "System", "module_type": config, "icon": "IconShieldLock", "order_no": 63},
            {"name": "Module Management", "text_id": "module_mgmt", "header": "System", "module_type": config, "icon": "IconAppWindow", "order_no": 65},
            {"name": "Configuration", "text_id": "configuration", "header": "System", "module_type": config, "icon": "IconSettings", "order_no": 67},
        ]

        parent_map = {}
        for p in parents:
            obj, _ = Module.objects.update_or_create(
                text_id=p['text_id'],
                defaults={k: v for k, v in p.items() if k != 'text_id'}
            )
            obj.parent = None
            obj.save()
            parent_map[p['text_id']] = obj

        # Standalone root modules (directly clickable, no children)
        standalone = [
            {"name": "Overview", "text_id": "overview", "header": "Workspace", "module_type": general, "url_path": "/dashboard", "icon": "IconLayoutDashboard", "order_no": 0},
            {"name": "AI Command Centre", "text_id": "ai_command_centre", "header": "Workspace", "module_type": general, "url_path": "/dashboard/ai-command", "icon": "IconBrain", "order_no": 1},
            {"name": "Competitor Intelligence", "text_id": "competitor_intelligence", "header": "Intelligence", "module_type": intel, "url_path": "/dashboard/intelligence/competitors", "icon": "IconSpy", "order_no": 15},
            {"name": "Sales Pipeline", "text_id": "sales_pipeline", "header": "Sales", "module_type": general, "url_path": "/dashboard/sales/pipeline", "icon": "IconChartInfographic", "order_no": 20},
            {"name": "Clients", "text_id": "clients", "header": "Sales", "module_type": general, "url_path": "/dashboard/sales/clients", "icon": "IconUsers", "order_no": 24},
            {"name": "Notifications", "text_id": "notifications", "header": "Communications", "module_type": general, "url_path": "/dashboard/communications/notifications", "icon": "IconBell", "order_no": 42},
            {"name": "Business Analytics", "text_id": "business_analytics", "header": "Analytics", "module_type": general, "url_path": "/dashboard/analytics/business", "icon": "IconChartPie", "order_no": 50},
            {"name": "Revenue Analytics", "text_id": "revenue_analytics", "header": "Analytics", "module_type": general, "url_path": "/dashboard/analytics/revenue", "icon": "IconCurrencyDollar", "order_no": 53},
            {"name": "Audit Logs", "text_id": "audit_logs", "header": "System", "module_type": config, "url_path": "/dashboard/system/audit-logs", "icon": "IconFileAnalytics", "order_no": 70},
        ]

        for s in standalone:
            obj, _ = Module.objects.update_or_create(
                text_id=s['text_id'],
                defaults={k: v for k, v in s.items() if k != 'text_id'}
            )
            obj.parent = None
            obj.save()

