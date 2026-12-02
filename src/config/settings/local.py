from config.settings.base import *
from config.telemetry import start_error_reporting

DEBUG = True
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])
STATIC_URL = "dev-static/"
SITE_URL = env.str("SITE_URL", default="http://localhost:8000")

start_error_reporting(SENTRY_DSN, environment="local")
