
"""Тесты чтения метаданных GGUF."""

import struct

import pytest

from pyluuna.ai.gguf_reader import (
    GGUFReadError,
    read_gguf_metadata,
)


def write_string(value: str) -> bytes:
    """Формирует строку в формате GGUF."""
    encoded = value.encode("utf-8")
    return struct.pack("<Q", len(encoded)) + encoded


def write_string_value(value: str) -> bytes:
    """Формирует значение строкового типа GGUF."""
    return struct.pack("<I", 8) + write_string(value)


def write_uint32_value(value: int) -> bytes:
    """Формирует значение типа UINT32."""
    return struct.pack("<I", 4) + struct.pack("<I", value)


def create_gguf_file(path) -> None:
    """Создаёт небольшой тестовый GGUF-файл."""
    entries = [
        (
            "general.architecture",
            write_string_value("llama"),
        ),
        (
            "general.name",
            write_string_value("Test Llama"),
        ),
        (
            "llama.context_length",
            write_uint32_value(4096),
        ),
        (
            "llama.block_count",
            write_uint32_value(32),
        ),
        (
            "tokenizer.ggml.tokens",
            (
                struct.pack("<I", 9)
                + struct.pack("<I", 8)
                + struct.pack("<Q", 2)
                + write_string("hello")
                + write_string("world")
            ),
        ),
    ]

    data = (
        b"GGUF"
        + struct.pack("<I", 3)
        + struct.pack("<Q", 100)
        + struct.pack("<Q", len(entries))
    )

    for key, value in entries:
        data += write_string(key) + value

    path.write_bytes(data)


def test_reads_gguf_metadata(tmp_path) -> None:
    """Проверяет чтение основных метаданных."""
    path = tmp_path / "test.gguf"
    create_gguf_file(path)

    metadata = read_gguf_metadata(path)

    assert metadata.version == 3
    assert metadata.tensor_count == 100
    assert metadata.metadata_count == 5
    assert metadata.architecture == "llama"
    assert metadata.name == "Test Llama"
    assert metadata.context_length == 4096
    assert metadata.block_count == 32


def test_skips_array_metadata(tmp_path) -> None:
    """Проверяет пропуск массивов без сохранения их содержимого."""
    path = tmp_path / "test.gguf"
    create_gguf_file(path)

    metadata = read_gguf_metadata(path)

    assert "tokenizer.ggml.tokens" not in metadata.values


def test_rejects_invalid_magic(tmp_path) -> None:
    """Проверяет отклонение файла с неправильной сигнатурой."""
    path = tmp_path / "invalid.gguf"
    path.write_bytes(b"NOPE" + bytes(32))

    with pytest.raises(GGUFReadError):
        read_gguf_metadata(path)


def test_rejects_missing_architecture(tmp_path) -> None:
    """Проверяет обязательное наличие архитектуры модели."""
    path = tmp_path / "missing_architecture.gguf"

    data = (
        b"GGUF"
        + struct.pack("<I", 3)
        + struct.pack("<Q", 0)
        + struct.pack("<Q", 1)
        + write_string("general.name")
        + write_string_value("Test Model")
    )

    path.write_bytes(data)

    with pytest.raises(GGUFReadError):
        read_gguf_metadata(path)


def test_rejects_truncated_file(tmp_path) -> None:
    """Проверяет обработку неполного GGUF-файла."""
    path = tmp_path / "truncated.gguf"
    path.write_bytes(b"GGUF")

    with pytest.raises(GGUFReadError):
        read_gguf_metadata(path)


def test_rejects_missing_file(tmp_path) -> None:
    """Проверяет обработку отсутствующего файла."""
    path = tmp_path / "missing.gguf"

    with pytest.raises(GGUFReadError):
        read_gguf_metadata(path)
