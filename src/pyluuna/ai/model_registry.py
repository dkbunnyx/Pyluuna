
"""Реестр локальных моделей Pyluuna."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class ModelFormat(StrEnum):
    """Поддерживаемые форматы моделей."""

    GGUF = "gguf"
    OLLAMA = "ollama"


@dataclass(slots=True)
class ModelInfo:
    """Сведения об обнаруженной локальной модели."""

    id: str
    name: str
    format: ModelFormat
    size_bytes: int
    path: Path | None = None
    source: str = "local"
    quantization: str | None = None
    parameter_size: str | None = None
    ollama_name: str | None = None

    # Метаданные GGUF
    gguf_version: int | None = None
    tensor_count: int | None = None
    architecture: str | None = None
    context_length: int | None = None
    block_count: int | None = None
    embedding_length: int | None = None
    attention_head_count: int | None = None
    attention_head_count_kv: int | None = None
    parameter_count: int | None = None
    file_type: int | None = None


class ModelRegistry:
    """Хранит обнаруженные модели в памяти приложения."""

    def __init__(self) -> None:
        self._models: dict[str, ModelInfo] = {}

    def add(self, model: ModelInfo) -> None:
        """Добавляет модель или обновляет уже зарегистрированную."""
        self._models[model.id] = model

    def add_many(self, models: list[ModelInfo]) -> None:
        """Добавляет несколько моделей."""
        for model in models:
            self.add(model)

    def get(self, model_id: str) -> ModelInfo | None:
        """Возвращает модель по идентификатору."""
        return self._models.get(model_id)

    def get_all(self) -> list[ModelInfo]:
        """Возвращает все зарегистрированные модели."""
        return list(self._models.values())

    def clear(self) -> None:
        """Очищает реестр."""
        self._models.clear()

    def __len__(self) -> int:
        return len(self._models)
