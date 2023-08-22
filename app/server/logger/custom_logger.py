import sys
from datetime import datetime, timezone

from loguru import logger

from app.server.config import config


def custom_filter(record):
    if isinstance(record['time'], datetime):
        utc_dt = record['time'].astimezone(timezone.utc)
        record['epoch_time'] = int(utc_dt.timestamp() * 1000)
    return True


FORMAT = '{level} | {time} | {message}'
logger.remove(0)
logger.add(sys.stdout, level=config.LOG_LEVEL, format=FORMAT, enqueue=True, backtrace=False, diagnose=False, serialize=config.LOG_SERIALIZER)
logger.add(f'logs/{config.LOG_FILE_NAME}.log', rotation='10 MB', format=FORMAT, enqueue=True, backtrace=False, diagnose=False, serialize=config.LOG_SERIALIZER)
logger.add(sys.stderr, level='ERROR', format=FORMAT, enqueue=True, backtrace=False, diagnose=False, serialize=config.LOG_SERIALIZER)
