"""Управление настройками Pyluuna."""

import json
from typing import Any

from pyluuna.settings.defaults import get_default_settings
from pyluuna.utils.paths import get_config_dir


class SettingsManager:
    """Загружает, изменяет и сохраняет настройки приложения."""

    def __init__(self) -> None:
        self.path = get_config_dir() / "settings.json"
        self.settings = get_default_settings()

        self.load()

    def load(self) -> None:
        """Загружает настройки из файла."""

        if not self.path.exists():
            return

        try:
            with self.path.open("r", encoding="utf-8") as file:
                saved_settings = json.load(file)

            self._merge_settings(self.settings, saved_settings)

        except (OSError, json.JSONDecodeError):
            self.settings = get_default_settings()

    def _merge_settings(
        self,
        defaults: dict,
        saved: dict,
    ) -> None:
        """Объединяет сохранённые настройки со стандартными."""

        for key, value in saved.items():
            if key not in defaults:
                defaults[key] = value
            elif isinstance(value, dict) and isinstance(defaults[key], dict):
                self._merge_settings(defaults[key], value)
            else:
                defaults[key] = value

    def save(self) -> None:
        """Сохраняет настройки в JSON-файл."""

        self.path.parent.mkdir(parents=True, exist_ok=True)

        temporary_path = self.path.with_suffix(".tmp")

        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(
                self.settings,
                file,
                ensure_ascii=False,
                indent=4,
            )

        temporary_path.replace(self.path)

    def get(self, section: str, key: str, default: Any = None) -> Any:
        """Возвращает значение настройки."""

        return self.settings.get(section, {}).get(key, default)

    def set(self, section: str, key: str, value: Any) -> None:
        """Изменяет значение настройки."""

        self.settings.setdefault(section, {})[key] = value

    def set_many(self, section: str, values: dict) -> None:
        """Изменяет несколько настроек одного раздела."""

        self.settings.setdefault(section, {}).update(values)

    def is_onboarding_completed(self) -> bool:
        """Проверяет, завершена ли первоначальная настройка."""

        return self.get(
            "application",
            "onboarding_completed",
            False,
        )

    def mark_onboarding_completed(self) -> None:
        """Отмечает первоначальную настройку завершённой."""

        self.set("application", "onboarding_completed", True)
        self.save()
