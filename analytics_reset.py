import json
import os
from datetime import datetime, time, timezone


RESET_FILE = os.path.join(
    os.path.dirname(__file__),
    "analytics_reset.json",
)


def get_reset_timestamp():
    override = os.getenv("SWEET_ANALYTICS_RESET_AT")
    if override:
        return parse_timestamp(override)

    if not os.path.exists(RESET_FILE):
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with open(RESET_FILE, "w", encoding="utf-8") as reset_file:
            json.dump(
                {
                    "start_timestamp": timestamp,
                    "reason": "Fresh Sweet Paradise analytics start",
                },
                reset_file,
                indent=2,
            )
        reset_file.close()

    with open(RESET_FILE, "r", encoding="utf-8") as reset_file:
        reset_data = json.load(reset_file)
    return parse_timestamp(reset_data["start_timestamp"])


def parse_timestamp(value):
    if isinstance(value, datetime):
        return value

    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"

    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc)
    return parsed


def mysql_timestamp(value=None):
    timestamp = value or get_reset_timestamp()
    local_timestamp = timestamp
    if local_timestamp.tzinfo is not None:
        local_timestamp = local_timestamp.astimezone()
        local_timestamp = local_timestamp.replace(tzinfo=None)
    return local_timestamp.strftime("%Y-%m-%d %H:%M:%S")


def reset_date():
    timestamp = get_reset_timestamp()
    if timestamp.tzinfo is not None:
        timestamp = timestamp.astimezone()
    return timestamp.date()
