
"""Тесты системы разрешений Pyluuna."""

import pytest

from pyluuna.system.permissions import (
    ActionCategory,
    PermissionManager,
    PermissionMode,
    PermissionRequest,
)


@pytest.fixture
def permission_manager() -> PermissionManager:
    """Создаёт менеджер разрешений."""

    return PermissionManager()


def create_request(
    category: ActionCategory = ActionCategory.FILES,
    dangerous: bool = False,
) -> PermissionRequest:
    """Создаёт тестовый запрос разрешения."""

    return PermissionRequest(
        action_id="test_action",
        category=category,
        description="Тестовое действие",
        dangerous=dangerous,
    )


def test_default_mode_is_ask(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет режим разрешений по умолчанию."""

    assert permission_manager.mode == PermissionMode.ASK


def test_all_categories_are_allowed_by_default(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет доступность всех категорий по умолчанию."""

    assert permission_manager.allowed_categories == frozenset(ActionCategory)


def test_ask_mode_without_callback_denies_action(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет запрет без подтверждения."""

    assert permission_manager.authorize(create_request()) is False


def test_ask_mode_with_approved_callback(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет разрешение после подтверждения."""

    permission_manager.set_confirmation_callback(
        lambda request: True,
    )

    assert permission_manager.authorize(create_request()) is True


def test_ask_mode_with_rejected_callback(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет отказ после отклонения подтверждения."""

    permission_manager.set_confirmation_callback(
        lambda request: False,
    )

    assert permission_manager.authorize(create_request()) is False


def test_allow_mode_permits_action(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет автоматическое разрешение действий."""

    permission_manager.set_mode(PermissionMode.ALLOW)

    assert permission_manager.authorize(create_request()) is True


def test_deny_mode_blocks_action(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет полный запрет действий."""

    permission_manager.set_mode(PermissionMode.DENY)
    permission_manager.set_confirmation_callback(
        lambda request: True,
    )

    assert permission_manager.authorize(create_request()) is False


def test_allow_mode_confirms_dangerous_action(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет подтверждение опасного действия."""

    permission_manager.set_mode(PermissionMode.ALLOW)
    permission_manager.set_confirmation_callback(
        lambda request: True,
    )

    assert permission_manager.authorize(
        create_request(dangerous=True),
    ) is True


def test_allow_mode_rejects_dangerous_action_without_callback(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет запрет опасного действия без подтверждения."""

    permission_manager.set_mode(PermissionMode.ALLOW)

    assert permission_manager.authorize(
        create_request(dangerous=True),
    ) is False


def test_dangerous_action_can_be_rejected(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет отклонение опасного действия."""

    permission_manager.set_mode(PermissionMode.ALLOW)
    permission_manager.set_confirmation_callback(
        lambda request: False,
    )

    assert permission_manager.authorize(
        create_request(dangerous=True),
    ) is False


def test_category_restriction_blocks_action(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет ограничение доступа к категории."""

    permission_manager.set_mode(PermissionMode.ALLOW)
    permission_manager.set_allowed_categories(
        {ActionCategory.SYSTEM},
    )

    assert permission_manager.authorize(
        create_request(ActionCategory.FILES),
    ) is False


def test_allowed_category_permits_action(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет доступ к разрешённой категории."""

    permission_manager.set_mode(PermissionMode.ALLOW)
    permission_manager.set_allowed_categories(
        {ActionCategory.FILES},
    )

    assert permission_manager.authorize(
        create_request(ActionCategory.FILES),
    ) is True


def test_empty_categories_block_all_actions(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет запрет действий при пустом списке категорий."""

    permission_manager.set_mode(PermissionMode.ALLOW)
    permission_manager.set_allowed_categories(set())

    assert permission_manager.authorize(create_request()) is False


def test_confirmation_callback_exception_denies_action(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет безопасную обработку ошибки подтверждения."""

    def failing_callback(request: PermissionRequest) -> bool:
        raise RuntimeError("Ошибка подтверждения")

    permission_manager.set_mode(PermissionMode.ALLOW)
    permission_manager.set_confirmation_callback(failing_callback)

    assert permission_manager.authorize(
        create_request(dangerous=True),
    ) is False


def test_allowed_categories_are_immutable(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет неизменяемость возвращаемого списка категорий."""

    categories = permission_manager.allowed_categories

    assert isinstance(categories, frozenset)
    assert ActionCategory.FILES in categories


def test_confirmation_receives_original_request(
    permission_manager: PermissionManager,
) -> None:
    """Проверяет передачу исходного запроса обработчику."""

    received_requests: list[PermissionRequest] = []

    def callback(request: PermissionRequest) -> bool:
        received_requests.append(request)
        return True

    permission_manager.set_confirmation_callback(callback)

    request = create_request(
        category=ActionCategory.APPLICATIONS,
        dangerous=True,
    )

    assert permission_manager.authorize(request) is True
    assert received_requests == [request]
