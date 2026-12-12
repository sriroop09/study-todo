"""Desktop notifications; failing to notify must never break the app."""


def notify(title: str, message: str) -> bool:
    try:
        from plyer import notification
        notification.notify(title=title, message=message, app_name="Study To-Do", timeout=8)
        return True
    except Exception:       # no backend, blocked DLL, notifications disabled...
        return False
