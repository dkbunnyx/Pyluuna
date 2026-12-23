"""Выполнение ограниченных системных диагностических операций."""

import platform
import shutil
from pathlib import Path
from typing import Any

from pyluuna.system.file_manager import FileManager


class CommandExecutor:
    """Предоставляет ограниченный набор системных операций."""

    def __init__(self, file_manager: FileManager) -> None:
        self.file_manager = file_manager

        self._commands = {
            "system_info": self.get_system_info,
            "disk_usage": self.get_disk_usage,
        }

    def get_available_commands(self) -> list[str]:
        """Возвращает список доступных операций."""

        return list(self._commands)

    def execute(
        self,
        command_id: str,
        **kwargs: Any,
    ) -> Any:
        """Выполняет только зарегистрированную операцию."""

        handler = self._commands.get(command_id)

        if handler is None:
            raise ValueError(
                f"Неизвестная системная операция: {command_id}"
            )

        return handler(**kwargs)

    @staticmethod
    def get_system_info() -> dict[str, str]:
        """Возвращает общие сведения об операционной системе."""

        return {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python": platform.python_version(),
        }

    def get_disk_usage(
        self,
        path: str | Path,
    ) -> dict[str, int | str]:
        """Возвращает сведения о диске в разрешённой области."""

        resolved = self.file_manager.resolve_allowed_path(path)

        usage = shutil.disk_usage(resolved)

        return {
            "path": str(resolved),
            "total_bytes": usage.total,
            "used_bytes": usage.used,
            "free_bytes": usage.free,
        }
