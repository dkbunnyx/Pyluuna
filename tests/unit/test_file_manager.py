"""Тесты безопасной работы с файлами и каталогами."""

from pathlib import Path

import pytest

from pyluuna.system.file_manager import (
    MAX_READ_SIZE,
    FileEntry,
    FileManager,
)


@pytest.fixture
def file_manager(tmp_path: Path) -> FileManager:
    """Создаёт файловый менеджер с временным разрешённым каталогом."""

    return FileManager(allowed_roots=[tmp_path])


def test_allowed_roots_returns_configured_roots(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет получение разрешённых каталогов."""

    assert file_manager.allowed_roots == (tmp_path.resolve(),)


def test_set_allowed_roots_updates_directories(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет обновление разрешённых каталогов."""

    new_root = tmp_path / "new_root"
    new_root.mkdir()

    file_manager.set_allowed_roots([new_root])

    assert file_manager.allowed_roots == (new_root.resolve(),)


def test_resolve_allowed_path_returns_resolved_path(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет разрешение допустимого пути."""

    file_path = tmp_path / "example.txt"
    file_path.write_text("Тест", encoding="utf-8")

    result = file_manager.resolve_allowed_path(file_path)

    assert result == file_path.resolve()


def test_rejects_path_outside_allowed_root(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет запрет доступа за пределами разрешённой области."""

    outside = tmp_path.parent / "outside.txt"

    with pytest.raises(PermissionError):
        file_manager.resolve_allowed_path(outside)


def test_list_directory_returns_entries(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет получение содержимого каталога."""

    (tmp_path / "folder").mkdir()
    (tmp_path / "example.txt").write_text("Пример", encoding="utf-8")

    entries = file_manager.list_directory(tmp_path)

    assert len(entries) == 2
    assert all(isinstance(entry, FileEntry) for entry in entries)

    assert entries[0].name == "folder"
    assert entries[0].is_directory is True

    assert entries[1].name == "example.txt"
    assert entries[1].is_directory is False
    assert entries[1].size_bytes == len("Пример".encode())


def test_list_directory_rejects_non_directory(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет отказ при попытке просмотреть файл как каталог."""

    file_path = tmp_path / "example.txt"
    file_path.write_text("Тест", encoding="utf-8")

    with pytest.raises(NotADirectoryError):
        file_manager.list_directory(file_path)


def test_list_directory_skips_symlinks(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет пропуск символических ссылок."""

    target = tmp_path / "target.txt"
    target.write_text("Тест", encoding="utf-8")

    link = tmp_path / "link.txt"

    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("Создание символических ссылок недоступно.")

    entries = file_manager.list_directory(tmp_path)

    assert all(entry.name != "link.txt" for entry in entries)


def test_read_text_returns_file_content(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет чтение текстового файла."""

    file_path = tmp_path / "example.txt"
    file_path.write_text("Привет, Pyluuna!", encoding="utf-8")

    result = file_manager.read_text(file_path)

    assert result == "Привет, Pyluuna!"


def test_read_text_rejects_missing_file(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет обработку отсутствующего файла."""

    with pytest.raises(FileNotFoundError):
        file_manager.read_text(tmp_path / "missing.txt")


def test_read_text_rejects_large_file(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет ограничение размера читаемого файла."""

    file_path = tmp_path / "large.txt"
    file_path.write_bytes(b"a" * (MAX_READ_SIZE + 1))

    with pytest.raises(ValueError):
        file_manager.read_text(file_path)


def test_read_text_rejects_symlink(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет запрет чтения через символическую ссылку."""

    target = tmp_path / "target.txt"
    target.write_text("Тест", encoding="utf-8")

    link = tmp_path / "link.txt"

    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("Создание символических ссылок недоступно.")

    with pytest.raises(PermissionError):
        file_manager.read_text(link)


def test_create_directory(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет создание каталога."""

    directory = tmp_path / "new_folder"

    result = file_manager.create_directory(directory)

    assert directory.is_dir()
    assert result == str(directory)


def test_create_directory_rejects_existing_directory(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет запрет повторного создания каталога."""

    directory = tmp_path / "existing"
    directory.mkdir()

    with pytest.raises(FileExistsError):
        file_manager.create_directory(directory)


def test_create_text_file(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет создание текстового файла."""

    file_path = tmp_path / "example.txt"

    result = file_manager.create_text_file(
        file_path,
        "Содержимое файла",
    )

    assert file_path.is_file()
    assert file_path.read_text(encoding="utf-8") == "Содержимое файла"
    assert result == str(file_path)


def test_create_text_file_rejects_existing_file(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет защиту существующего файла от перезаписи."""

    file_path = tmp_path / "example.txt"
    file_path.write_text("Старое содержимое", encoding="utf-8")

    with pytest.raises(FileExistsError):
        file_manager.create_text_file(file_path, "Новое содержимое")

    assert file_path.read_text(encoding="utf-8") == "Старое содержимое"


def test_create_text_file_rejects_missing_parent(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет обработку отсутствующего родительского каталога."""

    file_path = tmp_path / "missing" / "example.txt"

    with pytest.raises(FileNotFoundError):
        file_manager.create_text_file(file_path, "Тест")


def test_copy_file(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет копирование файла."""

    source = tmp_path / "source.txt"
    destination = tmp_path / "destination.txt"

    source.write_text("Копируемый файл", encoding="utf-8")

    result = file_manager.copy_file(source, destination)

    assert source.is_file()
    assert destination.read_text(encoding="utf-8") == "Копируемый файл"
    assert result == str(destination)


def test_copy_file_rejects_existing_destination(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет запрет перезаписи при копировании."""

    source = tmp_path / "source.txt"
    destination = tmp_path / "destination.txt"

    source.write_text("Исходный", encoding="utf-8")
    destination.write_text("Существующий", encoding="utf-8")

    with pytest.raises(FileExistsError):
        file_manager.copy_file(source, destination)

    assert destination.read_text(encoding="utf-8") == "Существующий"


def test_copy_file_rejects_symlink_source(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет запрет копирования символической ссылки."""

    target = tmp_path / "target.txt"
    target.write_text("Тест", encoding="utf-8")

    link = tmp_path / "link.txt"

    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("Создание символических ссылок недоступно.")

    with pytest.raises(PermissionError):
        file_manager.copy_file(link, tmp_path / "copy.txt")


def test_move_file(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет перемещение файла."""

    source = tmp_path / "source.txt"
    destination = tmp_path / "destination.txt"

    source.write_text("Перемещаемый файл", encoding="utf-8")

    result = file_manager.move_file(source, destination)

    assert not source.exists()
    assert destination.read_text(encoding="utf-8") == "Перемещаемый файл"
    assert result == str(destination)


def test_move_file_rejects_existing_destination(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет запрет перезаписи при перемещении."""

    source = tmp_path / "source.txt"
    destination = tmp_path / "destination.txt"

    source.write_text("Исходный", encoding="utf-8")
    destination.write_text("Существующий", encoding="utf-8")

    with pytest.raises(FileExistsError):
        file_manager.move_file(source, destination)

    assert source.exists()
    assert destination.read_text(encoding="utf-8") == "Существующий"


def test_move_file_rejects_symlink_source(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет запрет перемещения символической ссылки."""

    target = tmp_path / "target.txt"
    target.write_text("Тест", encoding="utf-8")

    link = tmp_path / "link.txt"

    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("Создание символических ссылок недоступно.")

    with pytest.raises(PermissionError):
        file_manager.move_file(link, tmp_path / "destination.txt")


def test_copy_file_rejects_destination_outside_root(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет запрет копирования за пределы разрешённой области."""

    source = tmp_path / "source.txt"
    source.write_text("Тест", encoding="utf-8")

    destination = tmp_path.parent / "outside.txt"

    with pytest.raises(PermissionError):
        file_manager.copy_file(source, destination)


def test_move_file_rejects_destination_outside_root(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет запрет перемещения за пределы разрешённой области."""

    source = tmp_path / "source.txt"
    source.write_text("Тест", encoding="utf-8")

    destination = tmp_path.parent / "outside.txt"

    with pytest.raises(PermissionError):
        file_manager.move_file(source, destination)


def test_create_file_rejects_destination_outside_root(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет запрет создания файла за пределами разрешённой области."""

    destination = tmp_path.parent / "outside.txt"

    with pytest.raises(PermissionError):
        file_manager.create_text_file(destination, "Тест")


def test_create_directory_rejects_destination_outside_root(
    file_manager: FileManager,
    tmp_path: Path,
) -> None:
    """Проверяет запрет создания каталога за пределами разрешённой области."""

    destination = tmp_path.parent / "outside_folder"

    with pytest.raises(PermissionError):
        file_manager.create_directory(destination)
