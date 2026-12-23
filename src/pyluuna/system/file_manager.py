
"""Безопасная работа с файлами и каталогами."""

import shutil
from dataclasses import dataclass
from pathlib import Path

MAX_READ_SIZE = 5 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class FileEntry:
    """Информация о файле или каталоге."""

    name: str
    path: str
    is_directory: bool
    size_bytes: int


class FileManager:
    """Выполняет файловые операции в разрешённых каталогах."""

    def __init__(
        self,
        allowed_roots: list[Path] | None = None,
    ) -> None:
        self._allowed_roots = [
            Path(root).expanduser().resolve()
            for root in (allowed_roots or [])
        ]

    @property
    def allowed_roots(self) -> tuple[Path, ...]:
        """Возвращает разрешённые корневые каталоги."""

        return tuple(self._allowed_roots)

    def set_allowed_roots(self, roots: list[Path]) -> None:
        """Обновляет разрешённые корневые каталоги."""

        self._allowed_roots = [
            Path(root).expanduser().resolve()
            for root in roots
        ]

    def _resolve_allowed(self, path: Path | str) -> Path:
        """Проверяет, находится ли путь внутри разрешённого каталога."""

        resolved = Path(path).expanduser().resolve()

        for root in self._allowed_roots:
            try:
                resolved.relative_to(root)
                return resolved
            except ValueError:
                continue

        raise PermissionError(
            "Путь находится за пределами разрешённых каталогов."
        )

    def resolve_allowed_path(self, path: Path | str) -> Path:
        """Возвращает путь после проверки разрешённой области."""

        return self._resolve_allowed(path)

    def _resolve_destination(self, path: Path | str) -> Path:
        """Проверяет путь назначения и его родительский каталог."""

        destination = Path(path).expanduser()

        if destination.name in {"", ".", ".."}:
            raise ValueError("Некорректное имя файла или каталога.")

        parent = self._resolve_allowed(destination.parent)
        return parent / destination.name

    @staticmethod
    def _reject_symlink(path: Path | str) -> Path:
        """Запрещает работу с символическими ссылками."""

        original = Path(path).expanduser()

        if original.is_symlink():
            raise PermissionError(
                "Операции с символическими ссылками запрещены."
            )

        return original

    def list_directory(
        self,
        path: Path | str,
    ) -> list[FileEntry]:
        """Возвращает содержимое разрешённого каталога."""

        directory = self._reject_symlink(path)
        directory = self._resolve_allowed(directory)

        if not directory.is_dir():
            raise NotADirectoryError(str(directory))

        entries = []

        for item in directory.iterdir():
            if item.is_symlink():
                continue

            resolved_item = self._resolve_allowed(item)
            is_directory = resolved_item.is_dir()

            entries.append(
                FileEntry(
                    name=item.name,
                    path=str(resolved_item),
                    is_directory=is_directory,
                    size_bytes=(
                        0 if is_directory else resolved_item.stat().st_size
                    ),
                )
            )

        return sorted(
            entries,
            key=lambda entry: (
                not entry.is_directory,
                entry.name.casefold(),
            ),
        )

    def read_text(
        self,
        path: Path | str,
        encoding: str = "utf-8",
    ) -> str:
        """Читает текстовый файл ограниченного размера."""

        file_path = self._reject_symlink(path)
        file_path = self._resolve_allowed(file_path)

        if not file_path.is_file():
            raise FileNotFoundError(str(file_path))

        if file_path.stat().st_size > MAX_READ_SIZE:
            raise ValueError(
                "Размер файла превышает допустимый лимит чтения."
            )

        with file_path.open("r", encoding=encoding, errors="replace") as file:
            content = file.read(MAX_READ_SIZE + 1)

        if len(content.encode(encoding, errors="replace")) > MAX_READ_SIZE:
            raise ValueError(
                "Размер файла превышает допустимый лимит чтения."
            )

        return content

    def create_directory(
        self,
        path: Path | str,
    ) -> str:
        """Создаёт каталог внутри разрешённой области."""

        directory = self._resolve_destination(path)

        if not directory.parent.is_dir():
            raise FileNotFoundError(
                "Родительский каталог не существует."
            )

        directory.mkdir(parents=False, exist_ok=False)
        return str(directory)

    def create_text_file(
        self,
        path: Path | str,
        content: str = "",
    ) -> str:
        """Создаёт новый текстовый файл."""

        file_path = self._resolve_destination(path)

        if not file_path.parent.is_dir():
            raise FileNotFoundError(
                "Родительский каталог не существует."
            )

        with file_path.open("x", encoding="utf-8") as file:
            file.write(content)

        return str(file_path)

    def copy_file(
        self,
        source: Path | str,
        destination: Path | str,
    ) -> str:
        """Копирует файл в разрешённый каталог."""

        source_path = self._reject_symlink(source)
        source_path = self._resolve_allowed(source_path)
        destination_path = self._resolve_destination(destination)

        if not source_path.is_file():
            raise FileNotFoundError(str(source_path))

        if destination_path.exists():
            raise FileExistsError(str(destination_path))

        if not destination_path.parent.is_dir():
            raise FileNotFoundError(
                "Каталог назначения не существует."
            )

        shutil.copy2(source_path, destination_path)
        return str(destination_path)

    def move_file(
        self,
        source: Path | str,
        destination: Path | str,
    ) -> str:
        """Перемещает файл в разрешённый каталог."""

        source_path = self._reject_symlink(source)
        source_path = self._resolve_allowed(source_path)
        destination_path = self._resolve_destination(destination)

        if not source_path.is_file():
            raise FileNotFoundError(str(source_path))

        if destination_path.exists():
            raise FileExistsError(str(destination_path))

        if not destination_path.parent.is_dir():
            raise FileNotFoundError(
                "Каталог назначения не существует."
            )

        shutil.move(
            str(source_path),
            str(destination_path),
        )

        return str(destination_path)
