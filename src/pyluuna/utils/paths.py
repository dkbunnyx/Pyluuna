from pathlib import Path

from platformdirs import user_data_dir

APP_NAME = "Pyluuna"
APP_AUTHOR = "Pyluuna"


def get_data_dir() -> Path:
    """Возвращает каталог пользовательских данных Pyluuna."""
    path = Path(user_data_dir(APP_NAME, APP_AUTHOR))
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_logs_dir() -> Path:
    """Возвращает каталог файлов журналов приложения."""
    path = get_data_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_models_dir() -> Path:
    """Возвращает каталог локальных ИИ-моделей."""
    path = get_data_dir() / "models"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_database_dir() -> Path:
    """Возвращает каталог базы данных приложения."""
    path = get_data_dir() / "database"
    path.mkdir(parents=True, exist_ok=True)
    return path
