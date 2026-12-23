
"""Тесты сканера локальных моделей."""

import struct
from pathlib import Path

from pyluuna.ai.model_registry import ModelFormat, ModelRegistry
from pyluuna.ai.model_scanner import ModelScanner


def _write_string(value: str) -> bytes:
    """Создаёт строку в формате GGUF."""

    encoded = value.encode("utf-8")
    return struct.pack("<Q", len(encoded)) + encoded


def _create_gguf(
    path: Path,
    *,
    name: str = "Test Llama",
    architecture: str = "llama",
    context_length: int = 4096,
    tensor_count: int = 291,
    file_type: int = 15,
    include_name: bool = True,
) -> Path:
    """Создаёт небольшой синтетический GGUF-файл для тестирования."""

    metadata = [
        (
            "general.architecture",
            8,
            _write_string(architecture),
        ),
        (
            f"{architecture}.context_length",
            4,
            struct.pack("<I", context_length),
        ),
        (
            "general.file_type",
            4,
            struct.pack("<I", file_type),
        ),
        (
            "general.parameter_count",
            10,
            struct.pack("<Q", 3_000_000_000),
        ),
    ]

    if include_name:
        metadata.append(
            (
                "general.name",
                8,
                _write_string(name),
            )
        )

    content = bytearray(b"GGUF")
    content.extend(struct.pack("<I", 3))
    content.extend(struct.pack("<Q", tensor_count))
    content.extend(struct.pack("<Q", len(metadata)))

    for key, value_type, value in metadata:
        content.extend(_write_string(key))
        content.extend(struct.pack("<I", value_type))
        content.extend(value)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)

    return path


def test_discovers_valid_gguf_and_reads_metadata(
    tmp_path: Path,
) -> None:
    """Проверяет обнаружение модели и чтение её характеристик."""

    model_path = _create_gguf(
        tmp_path / "model.gguf",
        name="Test Llama 3B",
        architecture="llama",
        context_length=4096,
        tensor_count=291,
    )

    scanner = ModelScanner()
    models = scanner.scan_directory(tmp_path)

    assert len(models) == 1

    model = models[0]

    assert model.name == "Test Llama 3B"
    assert model.format == ModelFormat.GGUF
    assert model.path == model_path.resolve()
    assert model.architecture == "llama"
    assert model.context_length == 4096
    assert model.tensor_count == 291
    assert model.parameter_count == 3_000_000_000
    assert model.gguf_version == 3


def test_uses_filename_when_metadata_name_is_missing(
    tmp_path: Path,
) -> None:
    """Проверяет использование имени файла при отсутствии названия модели."""

    _create_gguf(
        tmp_path / "custom-model.gguf",
        include_name=False,
    )

    scanner = ModelScanner()
    models = scanner.scan_directory(tmp_path)

    assert len(models) == 1
    assert models[0].name == "custom-model"


def test_detects_quantization_from_filename(
    tmp_path: Path,
) -> None:
    """Проверяет определение квантования по имени GGUF-файла."""

    _create_gguf(
        tmp_path / "llama-3b-Q4_K_M.gguf",
    )

    scanner = ModelScanner()
    models = scanner.scan_directory(tmp_path)

    assert len(models) == 1
    assert models[0].quantization == "Q4_K_M"


def test_ignores_corrupted_gguf_file(
    tmp_path: Path,
) -> None:
    """Проверяет пропуск повреждённого GGUF-файла."""

    (tmp_path / "broken.gguf").write_bytes(b"GGUF-invalid-data")

    scanner = ModelScanner()
    models = scanner.scan_directory(tmp_path)

    assert models == []


def test_ignores_non_gguf_files(
    tmp_path: Path,
) -> None:
    """Проверяет игнорирование файлов других форматов."""

    (tmp_path / "model.bin").write_bytes(b"some data")
    (tmp_path / "model.txt").write_text(
        "Not a model",
        encoding="utf-8",
    )

    scanner = ModelScanner()
    models = scanner.scan_directory(tmp_path)

    assert models == []


def test_scan_registers_discovered_models(
    tmp_path: Path,
) -> None:
    """Проверяет добавление найденных моделей в реестр."""

    _create_gguf(tmp_path / "first.gguf", name="First Model")
    _create_gguf(tmp_path / "second.gguf", name="Second Model")

    registry = ModelRegistry()
    scanner = ModelScanner(registry=registry)

    models = scanner.scan(
        [tmp_path],
        include_ollama=False,
    )

    assert len(models) == 2
    assert len(registry) == 2

    registered_models = registry.get_all()
    registered_names = {model.name for model in registered_models}

    assert registered_names == {
        "First Model",
        "Second Model",
    }


def test_skips_excluded_directories(
    tmp_path: Path,
) -> None:
    """Проверяет исключение служебных каталогов из поиска."""

    _create_gguf(
        tmp_path / "models" / "valid.gguf",
    )
    _create_gguf(
        tmp_path / ".venv" / "hidden.gguf",
    )

    scanner = ModelScanner()
    models = scanner.scan_directory(tmp_path)

    assert len(models) == 1
    assert models[0].path.name == "valid.gguf"


def test_scans_nested_directories(
    tmp_path: Path,
) -> None:
    """Проверяет рекурсивный поиск моделей."""

    _create_gguf(
        tmp_path / "models" / "nested" / "model.gguf",
    )

    scanner = ModelScanner()
    models = scanner.scan_directory(tmp_path)

    assert len(models) == 1
    assert models[0].path.name == "model.gguf"
