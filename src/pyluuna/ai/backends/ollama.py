"""Клиент для взаимодействия с локальным сервером Ollama."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from pyluuna.ai.model_registry import ModelFormat, ModelInfo


class OllamaError(Exception):
    """Ошибка взаимодействия с Ollama."""


class OllamaBackend:
    """Выполняет запросы к локальному API Ollama."""

    def __init__(self, base_url: str = "http://127.0.0.1:11434") -> None:
        self.base_url = base_url.rstrip("/")

    def _request(
        self,
        endpoint: str,
        payload: dict | None = None,
        timeout: int = 10,
    ) -> dict:
        """Отправляет HTTP-запрос локальному серверу Ollama."""
        url = f"{self.base_url}{endpoint}"

        headers = {"Content-Type": "application/json"}
        data = None

        if payload is not None:
            data = json.dumps(payload).encode("utf-8")

        request = Request(
            url,
            data=data,
            headers=headers,
            method="POST" if data is not None else "GET",
        )

        try:
            with urlopen(request, timeout=timeout) as response:
                result = json.loads(response.read().decode("utf-8"))

        except HTTPError as error:
            raise OllamaError(
                f"Ollama вернула HTTP-ошибку {error.code}."
            ) from error

        except URLError as error:
            raise OllamaError(
                "Не удалось подключиться к локальному серверу Ollama."
            ) from error

        except (TimeoutError, OSError) as error:
            raise OllamaError(
                "Истекло время ожидания ответа Ollama."
            ) from error

        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise OllamaError(
                "Ollama вернула некорректный ответ."
            ) from error

        if not isinstance(result, dict):
            raise OllamaError("Получен неожиданный формат ответа Ollama.")

        return result

    def is_available(self) -> bool:
        """Проверяет доступность локального API Ollama."""
        try:
            self._request("/api/version", timeout=3)
        except OllamaError:
            return False

        return True

    def get_version(self) -> str | None:
        """Возвращает версию установленной Ollama."""
        result = self._request("/api/version", timeout=3)
        version = result.get("version")

        return str(version) if version else None

    def list_models(self) -> list[ModelInfo]:
        """Получает список моделей, зарегистрированных в Ollama."""
        result = self._request("/api/tags")

        models = []

        for item in result.get("models", []):
            if not isinstance(item, dict):
                continue

            name = item.get("name") or item.get("model")

            if not name:
                continue

            details = item.get("details") or {}

            if not isinstance(details, dict):
                details = {}

            size = item.get("size", 0)

            if not isinstance(size, int):
                size = 0

            models.append(
                ModelInfo(
                    id=f"ollama:{name}",
                    name=str(name),
                    format=ModelFormat.OLLAMA,
                    size_bytes=size,
                    source="ollama",
                    quantization=details.get("quantization_level"),
                    parameter_size=details.get("parameter_size"),
                    ollama_name=str(name),
                )
            )

        return models

    def show_model(self, model_name: str) -> dict:
        """Получает подробные сведения о модели Ollama."""
        return self._request(
            "/api/show",
            payload={"model": model_name},
            timeout=15,
        )

    def generate(
        self,
        model_name: str,
        prompt: str,
        timeout: int = 120,
    ) -> str:
        """Выполняет простой пробный запрос к модели."""
        result = self._request(
            "/api/generate",
            payload={
                "model": model_name,
                "prompt": prompt,
                "stream": False,
            },
            timeout=timeout,
        )

        response = result.get("response")

        if not isinstance(response, str):
            raise OllamaError(
                "Модель не вернула текстовый ответ."
            )

        return response
