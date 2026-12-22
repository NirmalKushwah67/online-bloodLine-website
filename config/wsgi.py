import logging
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()

# Alias for Vercel serverless functions
app = application

logger = logging.getLogger(__name__)


def _init_vercel_demo_db():
    """On Vercel cold start, migrate /tmp/db.sqlite3 and seed demo data when DEMO_MODE=True."""
    if 'VERCEL' not in os.environ:
        return
    try:
        from django.core.management import call_command
        from django.db import connection

        existing_tables = connection.introspection.table_names()
        if not existing_tables:
            call_command('migrate', interactive=False)

        if os.environ.get('DEMO_MODE', '').lower() in ('true', '1', 't'):
            from users.models import User

            if not User.objects.exists():
                import seed_data

                seed_data.seed_demo_records(allow_demo_mode=True, quiet=True)
    except Exception:
        logger.exception("Vercel demo database initialization failed")


_init_vercel_demo_db()
