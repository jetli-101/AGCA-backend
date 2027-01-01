import os
import sys
import signal
import subprocess
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Start Django server, Celery worker, and Celery Beat together'

    def add_arguments(self, parser):
        parser.add_argument('--port', type=int, default=8000)

    def handle(self, *args, **options):
        port = options['port']
        venv_python = sys.executable
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        venv_celery = os.path.join(os.path.dirname(venv_python), 'celery')

        env = os.environ.copy()
        env['DJANGO_SETTINGS_MODULE'] = 'config.settings'

        procs = []

        self.stdout.write(self.style.SUCCESS('Starting SmoothSurf AI platform...'))

        self.stdout.write('  Starting Celery worker...')
        worker = subprocess.Popen(
            [venv_celery, '-A', 'config', 'worker', '-l', 'info', '--concurrency=2'],
            cwd=base_dir, env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        procs.append(worker)

        self.stdout.write('  Starting Celery Beat scheduler...')
        beat = subprocess.Popen(
            [venv_celery, '-A', 'config', 'beat', '-l', 'info'],
            cwd=base_dir, env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        procs.append(beat)

        self.stdout.write(self.style.SUCCESS(
            f'\n  AI Agents are LIVE and autonomous.\n'
            f'  Celery worker: PID {worker.pid}\n'
            f'  Celery Beat:   PID {beat.pid}\n'
            f'  Starting Django on port {port}...\n'
        ))

        def cleanup(signum, frame):
            self.stdout.write('\nShutting down...')
            for p in procs:
                try:
                    p.terminate()
                    p.wait(timeout=5)
                except Exception:
                    p.kill()
            sys.exit(0)

        signal.signal(signal.SIGINT, cleanup)
        signal.signal(signal.SIGTERM, cleanup)

        try:
            from django.core.management import call_command
            # The auto-reloader would run this command twice and start duplicate workers.
            call_command('runserver', f'0.0.0.0:{port}', use_reloader=False)
        finally:
            for p in procs:
                try:
                    p.terminate()
                except Exception:
                    pass
