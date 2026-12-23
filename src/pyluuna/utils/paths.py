"""Управление путями хранения данных Pyluuna."""

from pathlib import Path

from platformdirs import user_config_dir, user_data_dir

APP_NAME = "Pyluuna"
APP_AUTHOR = "Pyluuna"


def get_data_dir() -> Path:
    """Возвращает каталог служебных данных приложения."""

    path = Path(user_data_dir(APP_NAME, APP_AUTHOR))
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_config_dir() -> Path:
    """Возвращает каталог настроек приложения."""

    path = Path(user_config_dir(APP_NAME, APP_AUTHOR))
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_documents_dir() -> Path:
    """Возвращает каталог документов текущего пользователя Windows."""

    path = Path.home() / "Documents"

    if not path.exists():
        path.mkdir(parents=True, exist_ok=True)

    return path


def get_default_storage_dir() -> Path:
    """Возвращает стандартный каталог данных Pyluuna."""

    return get_documents_dir() / APP_NAME


def get_default_paths() -> dict[str, str]:
    """Возвращает стандартные расположения данных приложения."""

    root = get_default_storage_dir()

    return {
        "chats": str(root / "Chats"),
        "memory": str(root / "Memory"),
        "files": str(root / "Files"),
    }


def ensure_directory(path: str | Path) -> Path:
    """Создаёт каталог, если он ещё не существует."""

    directory = Path(path).expanduser()
    directory.mkdir(parents=True, exist_ok=True)

    return directory


def get_logs_dir() -> Path:
    """Возвращает каталог журналов приложения."""

    return ensure_directory(get_data_dir() / "logs")


def get_models_dir() -> Path:
    """Возвращает каталог локальных ИИ-моделей."""

    return ensure_directory(get_data_dir() / "models")


def get_database_dir() -> Path:
    """Возвращает каталог служебной базы данных."""

    return ensure_directory(get_data_dir() / "database")
