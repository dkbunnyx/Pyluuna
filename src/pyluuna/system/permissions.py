"""Управление разрешениями на взаимодействие с операционной системой."""

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum


class PermissionMode(StrEnum):
    """Режим взаимодействия с Windows."""

    ASK = "ask"
    ALLOW = "allow"
    DENY = "deny"


class ActionCategory(StrEnum):
    """Категории системных действий."""

    APPLICATIONS = "applications"
    FILES = "files"
    SYSTEM = "system"
    COMMANDS = "commands"


@dataclass(frozen=True, slots=True)
class PermissionRequest:
    """Запрос на разрешение выполнения действия."""

    action_id: str
    category: ActionCategory
    description: str
    dangerous: bool = False


ConfirmationCallback = Callable[[PermissionRequest], bool]


class PermissionManager:
    """Проверяет разрешения перед выполнением системных действий."""

    def __init__(
        self,
        mode: PermissionMode = PermissionMode.ASK,
        allowed_categories: set[ActionCategory] | None = None,
        confirmation_callback: ConfirmationCallback | None = None,
    ) -> None:
        self._mode = mode
        self._allowed_categories = (
            set(allowed_categories)
            if allowed_categories is not None
            else set(ActionCategory)
        )
        self._confirmation_callback = confirmation_callback

    @property
    def mode(self) -> PermissionMode:
        """Возвращает текущий режим разрешений."""

        return self._mode

    @property
    def allowed_categories(self) -> frozenset[ActionCategory]:
        """Возвращает разрешённые категории."""

        return frozenset(self._allowed_categories)

    def set_mode(self, mode: PermissionMode) -> None:
        """Изменяет режим разрешений."""

        self._mode = PermissionMode(mode)

    def set_allowed_categories(
        self,
        categories: set[ActionCategory],
    ) -> None:
        """Устанавливает список разрешённых категорий."""

        self._allowed_categories = set(categories)

    def set_confirmation_callback(
        self,
        callback: ConfirmationCallback | None,
    ) -> None:
        """Устанавливает обработчик запросов подтверждения."""

        self._confirmation_callback = callback

    def authorize(
        self,
        request: PermissionRequest,
    ) -> bool:
        """Проверяет, разрешено ли выполнение действия."""

        if self._mode == PermissionMode.DENY:
            return False

        if request.category not in self._allowed_categories:
            return False

        must_confirm = (
            self._mode == PermissionMode.ASK
            or request.dangerous
        )

        if not must_confirm:
            return True

        if self._confirmation_callback is None:
            return False

        try:
            return bool(self._confirmation_callback(request))
        except Exception:
            return False
