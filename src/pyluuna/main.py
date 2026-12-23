import sys

from pyluuna.core.application import create_application
from pyluuna.ui.main_window import MainWindow
from pyluuna.utils.logging import configure_logging


def main() -> int:
    """Запускает приложение Pyluuna."""
    logger = configure_logging()
    logger.info("Запуск Pyluuna 0.1.0")

    application = create_application(sys.argv)

    window = MainWindow()
    window.show()

    try:
        exit_code = application.exec()
    except Exception:
        logger.exception("Произошла непредвиденная ошибка приложения")
        return 1

    logger.info("Pyluuna завершила работу с кодом %s", exit_code)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
