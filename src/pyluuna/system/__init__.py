"""Подсистема взаимодействия Pyluuna с операционной системой."""

from pyluuna.system.action_registry import (
    ActionDefinition,
    ActionRegistry,
    ActionResult,
)
from pyluuna.system.application_manager import (
    ApplicationInfo,
    ApplicationManager,
)
from pyluuna.system.command_executor import CommandExecutor
from pyluuna.system.file_manager import (
    FileEntry,
    FileManager,
)
from pyluuna.system.permissions import (
    ActionCategory,
    PermissionManager,
    PermissionMode,
    PermissionRequest,
)
from pyluuna.system.windows import WindowsIntegration

__all__ = [
    "ActionCategory",
    "ActionDefinition",
    "ActionRegistry",
    "ActionResult",
    "ApplicationInfo",
    "ApplicationManager",
    "CommandExecutor",
    "FileEntry",
    "FileManager",
    "PermissionManager",
    "PermissionMode",
    "PermissionRequest",
    "WindowsIntegration",
]
