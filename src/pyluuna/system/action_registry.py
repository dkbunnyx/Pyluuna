"""Реестр доступных системных действий."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from pyluuna.system.permissions import (
    ActionCategory,
    PermissionManager,
    PermissionRequest,
)

ActionHandler = Callable[..., Any]


@dataclass(frozen=True, slots=True)
class ActionDefinition:
    """Описание зарегистрированного действия."""

    action_id: str
    category: ActionCategory
    description: str
    handler: ActionHandler = field(repr=False, compare=False)
    dangerous: bool = False


@dataclass(slots=True)
class ActionResult:
    """Результат выполнения системного действия."""

    success: bool
    action_id: str
    message: str
    data: Any = None


class ActionRegistry:
    """Регистрирует действия и контролирует их выполнение."""

    def __init__(self, permissions: PermissionManager) -> None:
        self.permissions = permissions
        self._actions: dict[str, ActionDefinition] = {}

    def register(
        self,
        action_id: str,
        category: ActionCategory,
        description: str,
        handler: ActionHandler,
        dangerous: bool = False,
    ) -> None:
        """Регистрирует новое действие."""

        if not action_id or not action_id.strip():
            raise ValueError("Идентификатор действия не может быть пустым.")

        if action_id in self._actions:
            raise ValueError(
                f"Действие уже зарегистрировано: {action_id}"
            )

        self._actions[action_id] = ActionDefinition(
            action_id=action_id,
            category=category,
            description=description,
            handler=handler,
            dangerous=dangerous,
        )

    def unregister(self, action_id: str) -> bool:
        """Удаляет действие из реестра."""

        return self._actions.pop(action_id, None) is not None

    def get(self, action_id: str) -> ActionDefinition | None:
        """Возвращает описание действия."""

        return self._actions.get(action_id)

    def get_all(self) -> list[ActionDefinition]:
        """Возвращает список зарегистрированных действий."""

        return list(self._actions.values())

    def execute(
        self,
        action_id: str,
        **kwargs: Any,
    ) -> ActionResult:
        """Проверяет разрешения и выполняет зарегистрированное действие."""

        action = self.get(action_id)

        if action is None:
            return ActionResult(
                success=False,
                action_id=action_id,
                message="Запрошенное действие не зарегистрировано.",
            )

        request = PermissionRequest(
            action_id=action.action_id,
            category=action.category,
            description=action.description,
            dangerous=action.dangerous,
        )

        if not self.permissions.authorize(request):
            return ActionResult(
                success=False,
                action_id=action_id,
                message="Выполнение действия запрещено или не подтверждено.",
            )

        try:
            result = action.handler(**kwargs)
        except (OSError, ValueError, TypeError, RuntimeError) as error:
            return ActionResult(
                success=False,
                action_id=action_id,
                message=f"Не удалось выполнить действие: {error}",
            )
        except Exception:
            return ActionResult(
                success=False,
                action_id=action_id,
                message="Произошла непредвиденная ошибка.",
            )

        return ActionResult(
            success=True,
            action_id=action_id,
            message="Действие успешно выполнено.",
            data=result,
        )
