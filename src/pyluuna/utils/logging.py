import logging
from logging.handlers import RotatingFileHandler

from pyluuna.utils.paths import get_logs_dir


def configure_logging() -> logging.Logger:
    """Настраивает систему журналирования приложения."""
    logger = logging.getLogger("pyluuna")
    logger.setLevel(logging.INFO)

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Вывод сообщений в консоль.
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    # Запись сообщений в файл с ограничением размера.
    file_handler = RotatingFileHandler(
        get_logs_dir() / "pyluuna.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger
