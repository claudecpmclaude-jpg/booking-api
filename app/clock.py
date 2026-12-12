from datetime import datetime
from zoneinfo import ZoneInfo

from .config import settings


def local_now() -> datetime:
    """Current wall-clock time in the business time zone, without tzinfo.

    Appointment times are stored as naive local times, so "now" has to be in the
    same zone. Using the server clock instead would shift every check by the
    server's UTC offset.
    """
    return datetime.now(ZoneInfo(settings.timezone)).replace(tzinfo=None, microsecond=0)
