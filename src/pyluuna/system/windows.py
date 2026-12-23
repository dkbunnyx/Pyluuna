"""Основной интерфейс взаимодействия Pyluuna с Windows."""

from pathlib import Path
from typing import Any

from pyluuna.system.action_registry import (
    ActionRegistry,
    ActionResult,
)
from pyluuna.system.application_manager import ApplicationManager
from pyluuna.system.command_executor import CommandExecutor
from pyluuna.system.file_manager import FileManager
from pyluuna.system.permissions import (
    ActionCategory,
    ConfirmationCallback,
    PermissionManager,
    PermissionMode,
)


class WindowsIntegration:
    """Объединяет системные инструменты Pyluuna."""

    def __init__(
        self,
        allowed_file_roots: list[Path] | None = None,
        permission_mode: PermissionMode = PermissionMode.ASK,
        confirmation_callback: ConfirmationCallback | None = None,
    ) -> None:
        self.permissions = PermissionManager(
            mode=permission_mode,
            confirmation_callback=confirmation_callback,
        )

        self.applications = ApplicationManager()
        self.files = FileManager(allowed_file_roots)
        self.commands = CommandExecutor(self.files)

        self.actions = ActionRegistry(self.permissions)

        self._register_actions()

    def _register_actions(self) -> None:
        """Регистрирует доступные системные действия."""

        self.actions.register(
            action_id="open_application",
            category=ActionCategory.APPLICATIONS,
            description="Открыть системное приложение.",
            handler=self.applications.open_application,
        )

        self.actions.register(
            action_id="list_directory",
            category=ActionCategory.FILES,
            description="Просмотреть содержимое разрешённой папки.",
            handler=self.files.list_directory,
        )

        self.actions.register(
            action_id="read_text_file",
            category=ActionCategory.FILES,
            description="Прочитать текстовый файл.",
            handler=self.files.read_text,
        )

        self.actions.register(
            action_id="create_directory",
            category=ActionCategory.FILES,
            description="Создать новую папку.",
            handler=self.files.create_directory,
        )

        self.actions.register(
            action_id="create_text_file",
            category=ActionCategory.FILES,
            description="Создать текстовый файл.",
            handler=self.files.create_text_file,
        )

        self.actions.register(
            action_id="copy_file",
            category=ActionCategory.FILES,
            description="Скопировать файл.",
            handler=self.files.copy_file,
        )

        self.actions.register(
            action_id="move_file",
            category=ActionCategory.FILES,
            description="Переместить файл.",
            handler=self.files.move_file,
        )

        self.actions.register(
            action_id="get_system_info",
            category=ActionCategory.SYSTEM,
            description="Получить сведения об операционной системе.",
            handler=self.commands.get_system_info,
        )

        self.actions.register(
            action_id="get_disk_usage",
            category=ActionCategory.SYSTEM,
            description="Получить сведения о свободном месте на диске.",
            handler=self.commands.get_disk_usage,
        )

    def execute(
        self,
        action_id: str,
        **kwargs: Any,
    ) -> ActionResult:
        """Выполняет действие через реестр с проверкой разрешений."""

        return self.actions.execute(action_id, **kwargs)

    def set_permission_mode(
        self,
        mode: PermissionMode,
    ) -> None:
        """Изменяет режим разрешений."""

        self.permissions.set_mode(mode)

    def set_allowed_categories(
        self,
        categories: set[ActionCategory],
    ) -> None:
        """Изменяет разрешённые категории действий."""

        self.permissions.set_allowed_categories(categories)

    def set_allowed_file_roots(
        self,
        roots: list[Path],
    ) -> None:
        """Изменяет список разрешённых каталогов."""

        self.files.set_allowed_roots(roots)
