import sys
from datetime import datetime, timezone

from loguru import logger


def custom_filter(record):
    if isinstance(record['time'], datetime):
        utc_dt = record['time'].astimezone(timezone.utc)
        record['epoch_time'] = int(utc_dt.timestamp() * 1000)
    return True


FORMAT = '{level} | {time} | {message}'
logger.remove(0)
logger.add(sys.stdout, level='DEBUG', format=FORMAT, enqueue=True, backtrace=False, diagnose=False, serialize=1)
logger.add('logs/app.log', rotation='10 MB', format=FORMAT, enqueue=True, backtrace=False, diagnose=False, serialize=1)
logger.add(sys.stderr, level='ERROR', format=FORMAT, enqueue=True, backtrace=False, diagnose=False, serialize=1)
