"""Поиск локальных моделей на компьютере."""

import os
import re
from collections.abc import Callable, Iterable
from pathlib import Path

from pyluuna.ai.backends.ollama import OllamaBackend, OllamaError
from pyluuna.ai.model_registry import ModelFormat, ModelInfo, ModelRegistry

EXCLUDED_DIRECTORIES = {
    "$recycle.bin",
    "system volume information",
    "windows",
    "program files",
    "program files (x86)",
    ".git",
    ".venv",
    "__pycache__",
    "node_modules",
}


class ModelScanner:
    """Ищет поддерживаемые модели в выбранных пользователем каталогах."""

    def __init__(
        self,
        registry: ModelRegistry | None = None,
        ollama_backend: OllamaBackend | None = None,
    ) -> None:
        self.registry = registry or ModelRegistry()
        self.ollama_backend = ollama_backend or OllamaBackend()

    @staticmethod
    def _get_quantization(filename: str) -> str | None:
        """Извлекает обозначение квантования из имени файла."""
        match = re.search(
            r"\b(Q[2-8](?:_[A-Z0-9]+)?|IQ[1-4]_[A-Z0-9]+)\b",
            filename.upper(),
        )

        return match.group(1) if match else None

    @staticmethod
    def _create_file_model(path: Path) -> ModelInfo | None:
        """Создаёт описание GGUF-файла."""
        try:
            if not path.is_file() or path.suffix.lower() != ".gguf":
                return None

            size = path.stat().st_size

        except (PermissionError, OSError):
            return None

        if size <= 0:
            return None

        return ModelInfo(
            id=f"gguf:{path.resolve()}",
            name=path.stem,
            format=ModelFormat.GGUF,
            size_bytes=size,
            path=path.resolve(),
            source="local",
            quantization=ModelScanner._get_quantization(path.name),
        )

    def scan_directory(
        self,
        root: Path,
        progress_callback: Callable[[Path], None] | None = None,
    ) -> list[ModelInfo]:
        """Рекурсивно ищет GGUF-файлы в выбранном каталоге."""
        root = Path(root).expanduser()

        if not root.exists() or not root.is_dir():
            return []

        found = []

        def ignore_errors(_: OSError) -> None:
            """Пропускает каталоги, к которым нет доступа."""

        for current_root, directories, filenames in os.walk(
            root,
            topdown=True,
            followlinks=False,
            onerror=ignore_errors,
        ):
            directories[:] = [
                directory
                for directory in directories
                if directory.lower() not in EXCLUDED_DIRECTORIES
            ]

            current_path = Path(current_root)

            if progress_callback is not None:
                progress_callback(current_path)

            for filename in filenames:
                if not filename.lower().endswith(".gguf"):
                    continue

                model = self._create_file_model(current_path / filename)

                if model is not None:
                    found.append(model)

        return found

    def scan(
        self,
        roots: Iterable[Path],
        include_ollama: bool = True,
        progress_callback: Callable[[Path], None] | None = None,
    ) -> list[ModelInfo]:
        """Ищет модели в выбранных каталогах и Ollama."""
        self.registry.clear()
        found = []
        scanned_roots = set()

        for root in roots:
            try:
                resolved_root = Path(root).expanduser().resolve()
            except (OSError, RuntimeError):
                continue

            if resolved_root in scanned_roots:
                continue

            scanned_roots.add(resolved_root)

            found.extend(
                self.scan_directory(
                    resolved_root,
                    progress_callback=progress_callback,
                )
            )

        if include_ollama:
            try:
                found.extend(self.ollama_backend.list_models())
            except OllamaError:
                pass

        unique_models = {
            model.id: model
            for model in found
        }

        result = list(unique_models.values())
        self.registry.add_many(result)

        return result
