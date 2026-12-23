"""Чтение метаданных GGUF-файлов без загрузки модели."""

import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import BinaryIO

MAX_STRING_SIZE = 16 * 1024 * 1024
MAX_METADATA_ENTRIES = 1_000_000
MAX_ARRAY_ELEMENTS = 100_000_000
MAX_ARRAY_DEPTH = 8


class GGUFReadError(Exception):
    """Ошибка чтения или разбора GGUF-файла."""


@dataclass(slots=True)
class GGUFMetadata:
    """Метаданные GGUF-модели."""

    path: Path
    version: int
    tensor_count: int
    metadata_count: int
    architecture: str | None = None
    name: str | None = None
    context_length: int | None = None
    block_count: int | None = None
    embedding_length: int | None = None
    attention_head_count: int | None = None
    attention_head_count_kv: int | None = None
    parameter_count: int | None = None
    file_type: int | None = None
    values: dict[str, object] = field(default_factory=dict)


def _read_exact(file: BinaryIO, size: int) -> bytes:
    """Читает указанное количество байтов."""
    data = file.read(size)

    if len(data) != size:
        raise GGUFReadError(
            "GGUF-файл неожиданно закончился во время чтения."
        )

    return data


def _read_uint32(file: BinaryIO) -> int:
    """Читает беззнаковое 32-битное число."""
    return struct.unpack("<I", _read_exact(file, 4))[0]


def _read_uint64(file: BinaryIO) -> int:
    """Читает беззнаковое 64-битное число."""
    return struct.unpack("<Q", _read_exact(file, 8))[0]


def _read_string(file: BinaryIO) -> str:
    """Читает строку GGUF с проверкой её размера."""
    length = _read_uint64(file)

    if length > MAX_STRING_SIZE:
        raise GGUFReadError(
            f"Строка GGUF превышает допустимый размер: {length} байт."
        )

    try:
        return _read_exact(file, length).decode("utf-8")
    except UnicodeDecodeError as error:
        raise GGUFReadError(
            "Не удалось декодировать строку GGUF."
        ) from error


def _read_scalar(file: BinaryIO, value_type: int) -> object:
    """Читает одно значение известного типа GGUF."""
    formats = {
        0: ("<B", 1),
        1: ("<b", 1),
        2: ("<H", 2),
        3: ("<h", 2),
        4: ("<I", 4),
        5: ("<i", 4),
        6: ("<f", 4),
        10: ("<Q", 8),
        11: ("<q", 8),
        12: ("<d", 8),
    }

    if value_type == 7:
        value = _read_exact(file, 1)[0]

        if value not in (0, 1):
            raise GGUFReadError(
                "Обнаружено некорректное логическое значение GGUF."
            )

        return bool(value)

    if value_type == 8:
        return _read_string(file)

    format_info = formats.get(value_type)

    if format_info is None:
        raise GGUFReadError(
            f"Неизвестный тип значения GGUF: {value_type}."
        )

    format_string, size = format_info

    return struct.unpack(
        format_string,
        _read_exact(file, size),
    )[0]


def _skip_value(
    file: BinaryIO,
    value_type: int,
    depth: int = 0,
) -> None:
    """Пропускает значение, не сохраняя его в памяти."""
    if depth > MAX_ARRAY_DEPTH:
        raise GGUFReadError(
            "Превышена допустимая глубина вложенности массива GGUF."
        )

    if value_type == 9:
        element_type = _read_uint32(file)
        element_count = _read_uint64(file)

        if element_count > MAX_ARRAY_ELEMENTS:
            raise GGUFReadError(
                "Количество элементов массива GGUF превышает лимит."
            )

        for _ in range(element_count):
            _skip_value(file, element_type, depth + 1)

        return

    _read_scalar(file, value_type)


def _read_metadata(
    file: BinaryIO,
) -> tuple[dict[str, object], int]:
    """Читает пары ключ-значение из GGUF."""
    metadata_count = _read_uint64(file)

    if metadata_count > MAX_METADATA_ENTRIES:
        raise GGUFReadError(
            "Количество записей метаданных GGUF превышает лимит."
        )

    values = {}

    for _ in range(metadata_count):
        key = _read_string(file)
        value_type = _read_uint32(file)

        if value_type == 9:
            _skip_value(file, value_type)
            continue

        values[key] = _read_scalar(file, value_type)

    return values, metadata_count


def _get_int(
    values: dict[str, object],
    key: str,
) -> int | None:
    """Получает целочисленное значение метаданных."""
    value = values.get(key)

    if isinstance(value, int) and not isinstance(value, bool):
        return value

    return None


def _get_string(
    values: dict[str, object],
    key: str,
) -> str | None:
    """Получает строковое значение метаданных."""
    value = values.get(key)

    if isinstance(value, str):
        return value

    return None


def read_gguf_metadata(path: Path) -> GGUFMetadata:
    """Читает заголовок и метаданные GGUF-файла."""
    path = Path(path).expanduser()

    try:
        if not path.is_file():
            raise GGUFReadError(
                f"Файл не найден или не является файлом: {path}"
            )

        with path.open("rb") as file:
            magic = _read_exact(file, 4)

            if magic != b"GGUF":
                raise GGUFReadError(
                    "Файл не является GGUF-моделью."
                )

            version = _read_uint32(file)

            if version not in (1, 2, 3):
                raise GGUFReadError(
                    f"Неподдерживаемая версия GGUF: {version}."
                )

            tensor_count = _read_uint64(file)
            values, metadata_count = _read_metadata(file)

    except GGUFReadError:
        raise

    except OSError as error:
        raise GGUFReadError(
            f"Не удалось прочитать GGUF-файл: {error}"
        ) from error

    architecture = _get_string(
        values,
        "general.architecture",
    )

    if architecture is None:
        raise GGUFReadError(
            "В GGUF-файле отсутствует архитектура модели."
        )

    prefix = f"{architecture}."

    return GGUFMetadata(
        path=path.resolve(),
        version=version,
        tensor_count=tensor_count,
        metadata_count=metadata_count,
        architecture=architecture,
        name=_get_string(values, "general.name"),
        context_length=_get_int(
            values,
            f"{prefix}context_length",
        ),
        block_count=_get_int(
            values,
            f"{prefix}block_count",
        ),
        embedding_length=_get_int(
            values,
            f"{prefix}embedding_length",
        ),
        attention_head_count=_get_int(
            values,
            f"{prefix}attention.head_count",
        ),
        attention_head_count_kv=_get_int(
            values,
            f"{prefix}attention.head_count_kv",
        ),
        parameter_count=_get_int(
            values,
            "general.parameter_count",
        ),
        file_type=_get_int(
            values,
            "general.file_type",
        ),
        values=values,
    )
