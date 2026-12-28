import json
from django.core.management.base import BaseCommand
from django_celery_beat.models import PeriodicTask, IntervalSchedule, CrontabSchedule


class Command(BaseCommand):
    help = 'Set up Celery Beat periodic schedules for AI agents'

    def handle(self, *args, **options):
        interval_30m, _ = IntervalSchedule.objects.get_or_create(
            every=30, period=IntervalSchedule.MINUTES,
        )
        interval_2h, _ = IntervalSchedule.objects.get_or_create(
            every=2, period=IntervalSchedule.HOURS,
        )
        interval_1h, _ = IntervalSchedule.objects.get_or_create(
            every=1, period=IntervalSchedule.HOURS,
        )
        interval_4h, _ = IntervalSchedule.objects.get_or_create(
            every=4, period=IntervalSchedule.HOURS,
        )

        schedules = [
            {
                'name': 'AI Boss Orchestration',
                'task': 'agents.tasks.ai_boss_orchestrate',
                'interval': interval_30m,
                'description': 'Central orchestrator — decides which agents to dispatch',
            },
            {
                'name': 'Discovery Cycle',
                'task': 'agents.tasks.run_discovery_cycle',
                'interval': interval_2h,
                'description': 'Discover new businesses in target markets',
            },
            {
                'name': 'Website Analysis Cycle',
                'task': 'agents.tasks.run_website_analysis_cycle',
                'interval': interval_4h,
                'description': 'Analyse websites of discovered businesses',
            },
            {
                'name': 'Signal Detection Cycle',
                'task': 'agents.tasks.run_signal_detection_cycle',
                'interval': interval_4h,
                'description': 'Detect buying signals from businesses',
            },
            {
                'name': 'Lead Qualification Cycle',
                'task': 'agents.tasks.run_lead_qualification_cycle',
                'interval': interval_1h,
                'description': 'Score and qualify unscored leads',
            },
            {
                'name': 'Follow-up Management Cycle',
                'task': 'agents.tasks.run_followup_cycle',
                'interval': interval_1h,
                'description': 'Manage overdue follow-ups',
            },
        ]

        for sched in schedules:
            task, created = PeriodicTask.objects.update_or_create(
                name=sched['name'],
                defaults={
                    'task': sched['task'],
                    'interval': sched['interval'],
                    'description': sched['description'],
                    'enabled': True,
                    'args': json.dumps([]),
                    'kwargs': json.dumps({}),
                },
            )
            action = 'Created' if created else 'Updated'
            self.stdout.write(self.style.SUCCESS(f'{action}: {task.name}'))

        self.stdout.write(self.style.SUCCESS(f'\nAll {len(schedules)} periodic schedules configured.'))
