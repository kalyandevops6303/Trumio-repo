import datetime
from datetime import timedelta, timezone


def has_expired(expiry: int) -> bool:
    """
    Checks if the given expiry timestamp has already passed.

    Args:
        expiry: The expiry timestamp to check.
    Returns:
        True if the expiry timestamp has already passed, False otherwise.
    """

    return expiry <= get_current_timestamp()


def get_current_date():

    return datetime.datetime.now(datetime.timezone.utc)


def get_current_timestamp() -> int:
    """
    Returns the current Unix timestamp in milliseconds.

    Returns:
        An integer representing the current Unix timestamp in milliseconds.
    """

    # Get the current timezone-aware datetime object in UTC
    current_time = datetime.datetime.now(timezone.utc)

    # Get the Unix epoch timestamp in seconds
    timestamp_seconds = current_time.timestamp()

    return int(timestamp_seconds * 1000)


def get_timestamp(expires_delta: timedelta = timedelta(hours=1)) -> int:
    """
    Generates a Unix epoch timestamp in milliseconds, given an optional time delta.

    Args:
        expires_delta: A timedelta object representing the time delta to add to the current time. Defaults to 1 hour.
    Returns:
        An integer representing the Unix epoch timestamp in milliseconds.
    """

    # Get the current timezone-aware datetime object in UTC
    current_time = datetime.datetime.now(timezone.utc)
    current_time = current_time + expires_delta

    # Get the Unix epoch timestamp in seconds
    timestamp_seconds = current_time.timestamp()

    return int(timestamp_seconds * 1000)


def get_timestamp_from_given_time(time_to_be_updated: int, expires_delta: timedelta = timedelta(hours=1)) -> int:
    """
    Generates a Unix epoch timestamp in milliseconds, given an optional time delta.

    Args:
        expires_delta: A timedelta object representing the time delta to add to the current time. Defaults to 1 hour.
    Returns:
        An integer representing the Unix epoch timestamp in milliseconds.
    """
    timestamp = time_to_be_updated / 1000  # Convert from milliseconds to seconds

    # Convert timestamp to datetime
    initial_datetime = datetime.datetime.utcfromtimestamp(timestamp)

    # Add 30 minutes
    final_datetime = initial_datetime + expires_delta
    # Convert back to timestamp in milliseconds
    final_timestamp = int(final_datetime.timestamp() * 1000)

    return (final_timestamp)


def get_current_date_time() -> datetime.datetime:
    """
    Returns the current date and time in UTC timezone.

    Returns:
        A datetime object representing the current date and time in UTC timezone.
    """

    return datetime.datetime.now(timezone.utc)


def get_n_previous_day_timestamp(days) -> int:
    """
    Returns the UNIX timestamp in milliseconds of `days` number of days ago at midnight UTC.

    Args:
        days: The number of days ago to retrieve the timestamp for.
    Returns:
        The timestamp in milliseconds.
    """

    prev_time = datetime.datetime.now(timezone.utc) - datetime.timedelta(days=days)
    midnight_prev_time = datetime.datetime.combine(prev_time, datetime.time.min)
    return int(midnight_prev_time.timestamp() * 1000)


def get_today_midnight_time() -> int:
    """
    Get the timestamp in milliseconds of the current day at midnight.

    Returns:
        The timestamp of the current day at midnight.
    """

    now = datetime.datetime.now(tz=timezone.utc)
    midnight_date = datetime.datetime(now.year, now.month, now.day, tzinfo=timezone.utc)  # Midnight
    return int(midnight_date.timestamp() * 1000)


def date_to_milliseconds(date_string: str, date_format: str = '%d-%m-%Y') -> int:
    """
    Convert a date string to milliseconds.
    Args:
        date_string: The input date string.
        date_format: The format of the input date string. Defaults to '%d-%m-%Y'.
    Returns:
        The date in milliseconds.
    """

    # Create a datetime object from the date string
    date_object = datetime.datetime.strptime(date_string, date_format).replace(tzinfo=timezone.utc)

    # Get the Unix epoch timestamp in seconds
    timestamp_seconds = date_object.timestamp()

    return int(timestamp_seconds * 1000)


def get_future_end_of_day_timestamp(days: int, existing_timestamp: int = None) -> int:
    """Get the UNIX timestamp in milliseconds of `days` number of days in the future at midnight UTC.

    Args:
        days (int): The number of days in the future to retrieve the timestamp for.
        existing_timestamp (int, optional): The existing timestamp in milliseconds. Defaults to None.

    Returns:
        int: The timestamp in milliseconds.
    """
    # Convert existing timestamp from milliseconds to seconds
    if existing_timestamp is not None:
        current_timestamp = datetime.datetime.utcfromtimestamp(existing_timestamp / 1000)
    else:
        current_timestamp = datetime.datetime.now(timezone.utc)

    # Calculate future time by adding specified number of days to current timestamp
    future_time = current_timestamp + datetime.timedelta(days=days)

    # Set future time to the last second of the day
    midnight_future_time = datetime.datetime.combine(future_time, datetime.time.max)

    # Convert future time to UTC timezone
    midnight_future_time_utc = midnight_future_time.replace(tzinfo=timezone.utc)

    # Convert future time to timestamp in milliseconds
    return int(midnight_future_time_utc.timestamp() * 1000)
