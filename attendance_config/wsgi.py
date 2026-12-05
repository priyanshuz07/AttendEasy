import os

from django.core.wsgi import get_wsgi_application

os.environ["DJANGO_SETTINGS_MODULE"] = "attendance_config.settings"
application = get_wsgi_application()
