import secrets

from decouple import config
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

        # Child modules mapped to their parent text_id
        children = [
            # Discovery → Discover Businesses, Global Opportunities
            ("discovery", {"name": "Discover Businesses", "text_id": "discover_businesses", "header": "Workspace", "module_type": general, "url_path": "/dashboard/discover", "order_no": 3}),
            ("discovery", {"name": "Global Opportunities", "text_id": "global_opportunities", "header": "Workspace", "module_type": general, "url_path": "/dashboard/opportunities", "order_no": 3}),
            # Lead Management → Qualified Leads, Companies, Contacts
            ("lead_management", {"name": "Qualified Leads", "text_id": "qualified_leads", "header": "Workspace", "module_type": general, "url_path": "/dashboard/leads", "order_no": 5}),
            ("lead_management", {"name": "Companies", "text_id": "companies", "header": "Workspace", "module_type": general, "url_path": "/dashboard/companies", "order_no": 5}),
            ("lead_management", {"name": "Contacts", "text_id": "contacts", "header": "Workspace", "module_type": general, "url_path": "/dashboard/contacts", "order_no": 6}),
            # Website Analysis → Website Intelligence, Digital Presence Gaps
            ("website_analysis", {"name": "Website Intelligence", "text_id": "website_intelligence", "header": "Intelligence", "module_type": intel, "url_path": "/dashboard/intelligence/websites", "order_no": 11}),
            ("website_analysis", {"name": "Digital Presence Gaps", "text_id": "digital_presence_gaps", "header": "Intelligence", "module_type": intel, "url_path": "/dashboard/intelligence/gaps", "order_no": 12}),
            # Market Intelligence → Buying Signals, Business Growth Radar, Industry Insights
            ("market_intelligence", {"name": "Buying Signals", "text_id": "buying_signals", "header": "Intelligence", "module_type": intel, "url_path": "/dashboard/intelligence/signals", "order_no": 14}),
            ("market_intelligence", {"name": "Business Growth Radar", "text_id": "business_growth_radar", "header": "Intelligence", "module_type": intel, "url_path": "/dashboard/intelligence/growth", "order_no": 14}),
            ("market_intelligence", {"name": "Industry Insights", "text_id": "industry_insights", "header": "Intelligence", "module_type": intel, "url_path": "/dashboard/intelligence/industries", "order_no": 15}),
            # Outreach → Outreach Centre, Proposals, Follow-ups
            ("outreach", {"name": "Outreach Centre", "text_id": "outreach_centre", "header": "Sales", "module_type": general, "url_path": "/dashboard/sales/outreach", "order_no": 22}),
            ("outreach", {"name": "Proposals", "text_id": "proposals", "header": "Sales", "module_type": general, "url_path": "/dashboard/sales/proposals", "order_no": 22}),
            ("outreach", {"name": "Follow-ups", "text_id": "follow_ups", "header": "Sales", "module_type": general, "url_path": "/dashboard/sales/follow-ups", "order_no": 23}),
            # AI Agents → Agent Control Centre, Workflows
            ("ai_agents", {"name": "Agent Control Centre", "text_id": "agent_control_centre", "header": "Autonomous Operations", "module_type": ops, "url_path": "/dashboard/operations/control", "order_no": 31}),
            ("ai_agents", {"name": "Workflows", "text_id": "workflows", "header": "Autonomous Operations", "module_type": ops, "url_path": "/dashboard/operations/workflows", "order_no": 32}),
            # Task Management → Task Queue, Execution History
            ("task_management", {"name": "Task Queue", "text_id": "task_queue", "header": "Autonomous Operations", "module_type": ops, "url_path": "/dashboard/operations/tasks", "order_no": 34}),
            ("task_management", {"name": "Execution History", "text_id": "execution_history", "header": "Autonomous Operations", "module_type": ops, "url_path": "/dashboard/operations/history", "order_no": 34}),
            # System Health → System Monitoring, Incident Management
            ("system_health", {"name": "System Monitoring", "text_id": "system_monitoring", "header": "Autonomous Operations", "module_type": ops, "url_path": "/dashboard/operations/monitoring", "order_no": 36}),
            ("system_health", {"name": "Incident Management", "text_id": "incident_management", "header": "Autonomous Operations", "module_type": ops, "url_path": "/dashboard/operations/incidents", "order_no": 36}),
            # Voice & Calls → Voice Assistant, Call History
            ("voice_calls", {"name": "Voice Assistant", "text_id": "voice_assistant", "header": "Communications", "module_type": general, "url_path": "/dashboard/communications/voice", "order_no": 41}),
            ("voice_calls", {"name": "Call History", "text_id": "call_history", "header": "Communications", "module_type": general, "url_path": "/dashboard/communications/calls", "order_no": 41}),
            # Performance → Lead Performance, Agent Performance
            ("performance_analytics", {"name": "Lead Performance", "text_id": "lead_performance", "header": "Analytics", "module_type": general, "url_path": "/dashboard/analytics/leads", "order_no": 52}),
            ("performance_analytics", {"name": "Agent Performance", "text_id": "agent_performance", "header": "Analytics", "module_type": general, "url_path": "/dashboard/analytics/agents", "order_no": 52}),
            # Users → User Register, User Tracker
            ("users_management", {"name": "User Register", "text_id": "users_register", "header": "System", "module_type": config, "url_path": "/dashboard/system/users", "order_no": 61}),
            ("users_management", {"name": "User Tracker", "text_id": "users_tracker", "header": "System", "module_type": config, "url_path": "/dashboard/system/users/tracker", "order_no": 62}),
            # Access Control → Roles, User Groups
            ("access_control", {"name": "Roles", "text_id": "roles_management", "header": "System", "module_type": config, "url_path": "/dashboard/system/roles", "order_no": 64}),
            ("access_control", {"name": "User Groups", "text_id": "user_groups", "header": "System", "module_type": config, "url_path": "/dashboard/system/user-groups", "order_no": 64}),
            # Module Management → Modules, Module Tree
            ("module_mgmt", {"name": "Modules", "text_id": "modules_management", "header": "System", "module_type": config, "url_path": "/dashboard/system/modules", "order_no": 66}),
            ("module_mgmt", {"name": "Module Tree", "text_id": "module_tree", "header": "System", "module_type": config, "url_path": "/dashboard/system/modules/tree", "order_no": 66}),
            # Configuration → Integrations, AI Model Config, Settings
            ("configuration", {"name": "Integrations", "text_id": "integrations", "header": "System", "module_type": config, "url_path": "/dashboard/system/integrations", "order_no": 68}),
            ("configuration", {"name": "AI Model Config", "text_id": "ai_model_config", "header": "System", "module_type": config, "url_path": "/dashboard/system/ai-config", "order_no": 68}),
            ("configuration", {"name": "Settings", "text_id": "settings", "header": "System", "module_type": config, "url_path": "/dashboard/system/settings", "order_no": 69}),
        ]

        for parent_tid, child_data in children:
            obj, _ = Module.objects.update_or_create(
                text_id=child_data['text_id'],
                defaults={k: v for k, v in child_data.items() if k != 'text_id'}
            )
            obj.parent = parent_map[parent_tid]
            obj.save()

        total = len(parents) + len(standalone) + len(children)
        self.stdout.write(f'  Modules: {total} ({len(parents)} parents, {len(standalone)} standalone, {len(children)} children)')

    def seed_roles(self):
        roles = [
            {"name": "System Admin", "text_id": "SystemAdmin", "description": "Full system access — manages users, roles, modules, agents and all configuration"},
            {"name": "Sales Manager", "text_id": "SalesManager", "description": "Manages sales pipeline, outreach, proposals and client relationships"},
            {"name": "Intelligence Analyst", "text_id": "IntelligenceAnalyst", "description": "Reviews business intelligence, website analysis, buying signals and competitor data"},
            {"name": "Operations Manager", "text_id": "OperationsManager", "description": "Manages AI agents, task queues, workflows, monitoring and incident response"},
            {"name": "Viewer", "text_id": "Viewer", "description": "Read-only access to dashboards, analytics and reports"},
        ]
        for r in roles:
            Role.objects.update_or_create(text_id=r['text_id'], defaults=r)
        self.stdout.write(f'  Roles: {len(roles)}')

    def seed_role_authorizations(self):
        full = ["Create", "Read", "Update", "Delete"]
        read_only = ["Read"]

        all_modules = list(Module.objects.values_list('text_id', flat=True))

        admin_role = Role.objects.get(text_id='SystemAdmin')
        for subject in all_modules:
            ModuleRoleAuthorization.objects.update_or_create(
                subject=subject, role=admin_role,
                defaults={'scopes': full, 'is_granted': True}
            )

        sales_subjects = [
            'overview', 'lead_management', 'qualified_leads', 'companies', 'contacts',
            'sales_pipeline', 'outreach', 'outreach_centre', 'proposals', 'follow_ups', 'clients',
            'business_analytics', 'performance_analytics', 'lead_performance', 'revenue_analytics', 'notifications',
        ]
        sales_role = Role.objects.get(text_id='SalesManager')
        for subject in sales_subjects:
            ModuleRoleAuthorization.objects.update_or_create(
                subject=subject, role=sales_role,
                defaults={'scopes': full, 'is_granted': True}
            )

        intel_subjects = [
            'overview', 'discovery', 'global_opportunities', 'discover_businesses',
            'lead_management', 'qualified_leads', 'companies', 'contacts',
            'website_analysis', 'website_intelligence', 'digital_presence_gaps',
            'market_intelligence', 'buying_signals', 'business_growth_radar',
            'competitor_intelligence', 'industry_insights',
            'business_analytics', 'performance_analytics', 'lead_performance',
        ]
        intel_role = Role.objects.get(text_id='IntelligenceAnalyst')
        for subject in intel_subjects:
            ModuleRoleAuthorization.objects.update_or_create(
                subject=subject, role=intel_role,
                defaults={'scopes': full, 'is_granted': True}
            )

        ops_subjects = [
            'overview', 'ai_agents', 'agent_control_centre', 'workflows',
            'task_management', 'task_queue', 'execution_history',
            'system_health', 'system_monitoring', 'incident_management',
            'performance_analytics', 'agent_performance', 'notifications',
        ]
        ops_role = Role.objects.get(text_id='OperationsManager')
        for subject in ops_subjects:
            ModuleRoleAuthorization.objects.update_or_create(
                subject=subject, role=ops_role,
                defaults={'scopes': full, 'is_granted': True}
            )

        viewer_role = Role.objects.get(text_id='Viewer')
        viewer_subjects = [
            'overview', 'lead_management', 'qualified_leads', 'companies',
            'business_analytics', 'performance_analytics',
            'lead_performance', 'agent_performance', 'revenue_analytics',
        ]
        for subject in viewer_subjects:
            ModuleRoleAuthorization.objects.update_or_create(
                subject=subject, role=viewer_role,
                defaults={'scopes': read_only, 'is_granted': True}
            )

        self.stdout.write('  Role authorizations seeded')

    def seed_agent_types(self):
        agents = [
            {"name": "Business Discovery Agent", "text_id": "business_discovery", "description": "Searches target countries and industries to discover potential clients"},
            {"name": "Website Intelligence Agent", "text_id": "website_intelligence", "description": "Analyses company websites for design, functionality and technology gaps"},
            {"name": "Opportunity Intelligence Agent", "text_id": "opportunity_intelligence", "description": "Identifies technology solutions relevant to discovered businesses"},
            {"name": "Buying Intent Agent", "text_id": "buying_intent", "description": "Monitors public indicators of technology purchasing intent"},
            {"name": "Decision Maker Research Agent", "text_id": "decision_maker_research", "description": "Researches publicly identifiable business decision-makers"},
            {"name": "Lead Qualification Agent", "text_id": "lead_qualification", "description": "Scores every discovered business from 0 to 100"},
            {"name": "Competitor Intelligence Agent", "text_id": "competitor_intelligence", "description": "Researches competing software agencies and technology companies"},
            {"name": "Sales Research Agent", "text_id": "sales_research", "description": "Produces comprehensive research reports for qualified businesses"},
            {"name": "Outreach Generation Agent", "text_id": "outreach_generation", "description": "Generates personalised cold emails, messages and proposals"},
            {"name": "Follow-up Recommendation Agent", "text_id": "follow_up_recommendation", "description": "Monitors lead status and recommends follow-up actions"},
            {"name": "Proposal Generation Agent", "text_id": "proposal_generation", "description": "Generates professional business proposals"},
            {"name": "Reporting & Analytics Agent", "text_id": "reporting_analytics", "description": "Generates daily, weekly, monthly and performance reports"},
        ]
        for a in agents:
            AgentType.objects.update_or_create(text_id=a['text_id'], defaults=a)
        self.stdout.write(f'  Agent types: {len(agents)}')

    def seed_agent_permissions(self):
        permissions_map = {
            "business_discovery": [
                ("search_businesses", "*", False, "Search for businesses via configured providers"),
                ("create_lead", "leads", False, "Create new lead records from discoveries"),
                ("read_config", "settings", False, "Read target countries, industries, discovery settings"),
            ],
            "website_intelligence": [
                ("inspect_website", "*", False, "Analyse publicly accessible websites"),
                ("update_lead", "leads", False, "Update lead records with website analysis"),
                ("read_lead", "leads", False, "Read lead data for website inspection"),
            ],
            "opportunity_intelligence": [
                ("read_lead", "leads", False, "Read lead and company data"),
                ("update_lead", "leads", False, "Attach opportunity analysis to leads"),
            ],
            "buying_intent": [
                ("search_signals", "*", False, "Search for public buying intent signals"),
                ("update_lead", "leads", False, "Attach buying signals to leads"),
            ],
            "decision_maker_research": [
                ("search_contacts", "*", False, "Research public business contacts"),
                ("create_contact", "contacts", False, "Create contact records"),
                ("update_lead", "leads", False, "Link contacts to leads"),
            ],
            "lead_qualification": [
                ("read_lead", "leads", False, "Read all lead data for scoring"),
                ("update_lead", "leads", False, "Update qualification scores"),
            ],
            "competitor_intelligence": [
                ("search_competitors", "*", False, "Research competing agencies"),
                ("create_competitor", "competitors", False, "Create competitor records"),
                ("read_competitor", "competitors", False, "Read competitor data"),
            ],
            "sales_research": [
                ("read_lead", "leads", False, "Read lead data for reports"),
                ("create_report", "reports", False, "Generate research reports"),
            ],
            "outreach_generation": [
                ("read_lead", "leads", False, "Read lead data for personalisation"),
                ("create_outreach", "outreach", True, "Create outreach drafts (requires approval)"),
            ],
            "follow_up_recommendation": [
                ("read_lead", "leads", False, "Read lead and outreach history"),
                ("create_follow_up", "outreach", False, "Create follow-up recommendations"),
            ],
            "proposal_generation": [
                ("read_lead", "leads", False, "Read lead data for proposals"),
                ("create_proposal", "proposals", True, "Generate proposals (requires approval)"),
            ],
            "reporting_analytics": [
                ("read_all", "*", False, "Read all system data for reporting"),
                ("create_report", "reports", False, "Generate analytics reports"),
            ],
        }

        count = 0
        for agent_text_id, perms in permissions_map.items():
            agent_type = AgentType.objects.get(text_id=agent_text_id)
            for permission, resource, requires_approval, description in perms:
                AgentPermission.objects.update_or_create(
                    agent_type=agent_type, permission=permission, resource=resource,
                    defaults={'requires_approval': requires_approval, 'description': description, 'is_granted': True}
                )
                count += 1
        self.stdout.write(f'  Agent permissions: {count}')

    def seed_admin_user(self):
        admin_role = Role.objects.get(text_id='SystemAdmin')
        user, created = User.objects.get_or_create(
            email='admin@smoothsurf.com',
            defaults={
                'username': 'admin',
                'first_name': 'System',
                'last_name': 'Admin',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        if created:
            password = config('ADMIN_PASSWORD', default='') or secrets.token_urlsafe(12)
            user.set_password(password)
            user.save()
            self.stdout.write('  Admin user created: admin@smoothsurf.com')
            if not config('ADMIN_PASSWORD', default=''):
                self.stdout.write(f'  Generated password (shown once): {password}')
        UserRole.objects.get_or_create(user=user, role=admin_role)
        self.stdout.write('  Admin user has SystemAdmin role')
