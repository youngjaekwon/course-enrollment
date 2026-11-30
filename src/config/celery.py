import logging.config
import os

from celery import Celery
from celery.signals import setup_logging, worker_process_init
from django.conf import settings
from django_structlog.celery.receivers import CeleryReceiver

from config.telemetry import start_telemetry

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")

app = Celery("config")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

task_log_receiver = CeleryReceiver()
task_log_receiver.connect_signals()


@setup_logging.connect
def use_django_logging(**_: object) -> None:
    logging.config.dictConfig(settings.LOGGING)


@worker_process_init.connect
def start_worker_observability(**_: object) -> None:
    start_telemetry("worker")
    task_log_receiver.connect_worker_signals()
