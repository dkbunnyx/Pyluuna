"""Главная точка входа приложения Pyluuna."""

import sys

from pyluuna.core.application import create_application
from pyluuna.settings.manager import SettingsManager
from pyluuna.ui.dialogs.onboarding_dialog import OnboardingDialog
from pyluuna.ui.main_window import MainWindow
from pyluuna.utils.logging import configure_logging


def main() -> int:
    """Запускает приложение Pyluuna."""

    logger = configure_logging()
    logger.info("Запуск Pyluuna 0.1.0")

    application = create_application(sys.argv)
    settings_manager = SettingsManager()

    if not settings_manager.is_onboarding_completed():
        onboarding = OnboardingDialog(settings_manager)

        if onboarding.exec() != OnboardingDialog.DialogCode.Accepted:
            logger.info("Первоначальная настройка отменена.")
            return 0

        result = onboarding.get_result()

        settings_manager.set_many("storage", result["storage"])
        settings_manager.set_many("personality", result["personality"])
        settings_manager.mark_onboarding_completed()

    window = MainWindow()
    window.show()

    try:
        exit_code = application.exec()
    except Exception:
        logger.exception(
            "Произошла непредвиденная ошибка приложения."
        )
        return 1

    logger.info(
        "Pyluuna завершила работу с кодом %s",
        exit_code,
    )

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
