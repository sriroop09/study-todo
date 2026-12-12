"""User preferences, stored as text in the settings table."""
from database.repository import Repository

# key: (default, allowed values)
OPTIONS = {
    "appearance": ("light", ("light", "dark")),
    "focus_min": (25, (15, 20, 25, 30, 45, 50, 60)),
    "break_min": (5, (5, 10, 15)),
    "reminders": (True, (True, False)),
    "remind_before": (60, (10, 30, 60, 1440)),
    "sound": (True, (True, False)),
}


class SettingsService:
    def __init__(self, repo: Repository):
        self.repo = repo

    def get(self, key: str):
        """The stored value, or the default if missing or no longer valid."""
        default, allowed = OPTIONS[key]
        stored = self.repo.get_setting(key)
        return next((v for v in allowed if str(v) == stored), default)

    def set(self, key: str, value) -> None:
        if value not in OPTIONS[key][1]:
            raise ValueError(f"{value!r} is not a valid {key}")
        self.repo.set_setting(key, str(value))
