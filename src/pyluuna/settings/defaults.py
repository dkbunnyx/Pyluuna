"""Стандартные настройки Pyluuna."""

from pyluuna.utils.paths import get_default_paths

DEFAULT_SETTINGS = {
    "application": {
        "version": "0.1.0",
        "onboarding_completed": False,
    },
    "storage": {
        "paths": get_default_paths(),
        "remind_about_old_locations": True,
    },
    "personality": {
        "mode": "pyluuna",
        "initial_profile_pending": True,
        "profile_messages_target": 10,
    },
    "memory": {
        "automatic_extraction": True,
        "require_confirmation": False,
        "notifications": True,
    },
}


def get_default_settings() -> dict:
    """Возвращает копию стандартных настроек."""

    import copy

    return copy.deepcopy(DEFAULT_SETTINGS)
