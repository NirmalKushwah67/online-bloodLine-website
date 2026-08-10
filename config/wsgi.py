import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()

# Alias for Vercel serverless functions
app = application

from django.conf import settings

# Auto-migrate and seed for Vercel serverless environment if using SQLite
if 'VERCEL' in os.environ and 'sqlite3' in settings.DATABASES['default']['ENGINE']:
    try:
        from django.core.management import call_command
        call_command('migrate', interactive=False)
        try:
            import seed_data
            seed_data.run_seed()
        except Exception:
            pass
    except Exception as e:
        print("Vercel DB Init Notice:", e)
