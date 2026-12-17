from datetime import datetime, timedelta, timezone


def current_utc() -> datetime:
    """Return naive UTC datetime compatible with SQLite columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def add_hours(dt: datetime, hours: int) -> datetime:
    return dt + timedelta(hours=hours)


def is_expired(expires_at: datetime, reference_time: datetime = None) -> bool:
    if not expires_at:
        return False
    ref = reference_time or current_utc()
    return expires_at < ref


def format_date(dt) -> str:
    if not dt:
        return "—"
    return dt.strftime("%d %b %Y")


def format_datetime(dt) -> str:
    if not dt:
        return "—"
    return dt.strftime("%d %b %Y, %I:%M %p")


def time_ago(dt: datetime) -> str:
    """Convert a UTC timestamp into a natural human-readable relative label."""
    if not dt:
        return ""
    diff = current_utc() - dt
    seconds = int(diff.total_seconds())
    if seconds < 60:
        return "Just now"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes}m ago"
    hours = minutes // 60
    if hours < 24:
        return f"{hours}h ago"
    days = hours // 24
    if days == 1:
        return "Yesterday"
    if days < 30:
        return f"{days}d ago"
    return dt.strftime("%d %b %Y")
