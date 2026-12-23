
"""Безопасное чтение метаданных GGUF без загрузки модели."""

import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import BinaryIO

MAX_HEADER_SIZE = 64 * 1024 * 1024
MAX_STRING_SIZE = 1024 * 1024
MAX_METADATA_ENTRIES = 100_000
MAX_ARRAY_ELEMENTS = 100_000
MAX_TENSOR_COUNT = 10_000_000

SCALAR_FORMATS = {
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

FIXED_ARRAY_SIZES = {
    **{value_type: size for value_type, (_, size) in SCALAR_FORMATS.items()},
    7: 1,
}

METADATA_KEYS = {
    "general.architecture",
    "general.name",
    "general.parameter_count",
    "general.file_type",
}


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
    """Читает строго заданное количество байтов."""

    if size < 0:
        raise GGUFReadError("Получен отрицательный размер данных.")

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


def _check_header_size(file: BinaryIO, start: int) -> None:
    """Проверяет, что чтение не вышло за лимит заголовка."""

    if file.tell() - start > MAX_HEADER_SIZE:
        raise GGUFReadError(
            "Метаданные GGUF превышают допустимый размер."
        )


def _read_string(file: BinaryIO) -> str:
    """Читает строку GGUF с ограничением её размера."""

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
    """Читает одно скалярное значение GGUF."""

    if value_type == 7:
        value = _read_exact(file, 1)[0]

        if value not in (0, 1):
            raise GGUFReadError(
                "Обнаружено некорректное логическое значение GGUF."
            )

        return bool(value)

    if value_type == 8:
        return _read_string(file)

    format_info = SCALAR_FORMATS.get(value_type)

    if format_info is None:
        raise GGUFReadError(
            f"Неизвестный тип значения GGUF: {value_type}."
        )

    format_string, size = format_info

    return struct.unpack(
        format_string,
        _read_exact(file, size),
    )[0]


def _skip_bytes(
    file: BinaryIO,
    size: int,
    file_size: int,
) -> None:
    """Пропускает ограниченный диапазон файла."""

    if size < 0 or size > MAX_HEADER_SIZE:
        raise GGUFReadError("Некорректный размер массива GGUF.")

    current_position = file.tell()

    if current_position + size > file_size:
        raise GGUFReadError(
            "Массив GGUF выходит за пределы файла."
        )

    file.seek(size, 1)


def _skip_array(
    file: BinaryIO,
    file_size: int,
) -> None:
    """Пропускает массив, не сохраняя его содержимое."""

    element_type = _read_uint32(file)
    element_count = _read_uint64(file)

    if element_count > MAX_ARRAY_ELEMENTS:
        raise GGUFReadError(
            "Количество элементов массива GGUF превышает лимит."
        )

    if element_type == 9:
        raise GGUFReadError(
            "Вложенные массивы GGUF не поддерживаются."
        )

    fixed_size = FIXED_ARRAY_SIZES.get(element_type)

    if fixed_size is not None:
        _skip_bytes(
            file,
            element_count * fixed_size,
            file_size,
        )
        return

    if element_type != 8:
        raise GGUFReadError(
            f"Неизвестный тип элементов массива: {element_type}."
        )

    # Строковые массивы требуют проверки каждой длины.
    total_string_bytes = 0

    for _ in range(element_count):
        length = _read_uint64(file)

        if length > MAX_STRING_SIZE:
            raise GGUFReadError(
                "Строка внутри массива GGUF превышает лимит."
            )

        total_string_bytes += length

        if total_string_bytes > MAX_HEADER_SIZE:
            raise GGUFReadError(
                "Строковый массив GGUF превышает допустимый размер."
            )

        _skip_bytes(file, length, file_size)


def _is_relevant_key(key: str) -> bool:
    """Определяет, нужно ли сохранять метаданные."""

    if key in METADATA_KEYS:
        return True

    suffixes = (
        ".context_length",
        ".block_count",
        ".embedding_length",
        ".attention.head_count",
        ".attention.head_count_kv",
    )

    return key.endswith(suffixes)


def _read_metadata(
    file: BinaryIO,
    file_size: int,
) -> tuple[dict[str, object], int]:
    """Читает метаданные, сохраняя только полезные поля."""

    metadata_start = file.tell()
    metadata_count = _read_uint64(file)

    if metadata_count > MAX_METADATA_ENTRIES:
        raise GGUFReadError(
            "Количество записей метаданных GGUF превышает лимит."
        )

    values: dict[str, object] = {}

    for _ in range(metadata_count):
        _check_header_size(file, metadata_start)

        key = _read_string(file)
        value_type = _read_uint32(file)

        if value_type == 9:
            _skip_array(file, file_size)
        else:
            value = _read_scalar(file, value_type)

            if _is_relevant_key(key):
                values[key] = value

        _check_header_size(file, metadata_start)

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
    """Читает заголовок GGUF без загрузки тензорных данных."""

    path = Path(path).expanduser()

    try:
        if not path.is_file():
            raise GGUFReadError(
                f"Файл не найден или не является файлом: {path}"
            )

        file_size = path.stat().st_size

        with path.open("rb") as file:
            magic = _read_exact(file, 4)

            if magic != b"GGUF":
                raise GGUFReadError(
                    "Файл не является GGUF-моделью."
                )

            version = _read_uint32(file)

            if version not in (2, 3):
                raise GGUFReadError(
                    f"Неподдерживаемая версия GGUF: {version}."
                )

            tensor_count = _read_uint64(file)

            if tensor_count > MAX_TENSOR_COUNT:
                raise GGUFReadError(
                    "Количество тензоров GGUF превышает лимит."
                )

            values, metadata_count = _read_metadata(
                file,
                file_size,
            )

    except GGUFReadError:
        raise
    except (OSError, OverflowError, ValueError, struct.error) as error:
        raise GGUFReadError(
            f"Не удалось прочитать GGUF-файл: {error}"
        ) from error

    architecture = _get_string(
        values,
        "general.architecture",
    )

    if not architecture:
        raise GGUFReadError(
            "В GGUF-файле отсутствует архитектура модели."
        )

    prefix = f"{architecture}."

    try:
        resolved_path = path.resolve()
    except (OSError, RuntimeError) as error:
        raise GGUFReadError(
            f"Не удалось определить путь GGUF-файла: {error}"
        ) from error

    return GGUFMetadata(
        path=resolved_path,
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
