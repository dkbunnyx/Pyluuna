"""Подбор рекомендуемого размера локальной модели."""

from dataclasses import dataclass, field

from pyluuna.hardware.scanner import HardwareProfile

GIB = 1024**3


@dataclass(slots=True)
class ModelRecommendation:
    """Рекомендация по характеристикам модели."""

    profile: str
    parameter_range: str
    preferred_quantization: str
    estimated_memory_gb: float
    explanation: str
    execution_mode: str = "unknown"
    required_disk_gb: float = 0.0
    is_recommended: bool = False
    warnings: list[str] = field(default_factory=list)


@dataclass(slots=True)
class _ModelCandidate:
    """Внутреннее описание кандидата для рекомендации."""

    profile: str
    parameter_range: str
    memory_gb: float
    disk_gb: float


def _get_available_vram(hardware: HardwareProfile) -> int:
    """Возвращает суммарный объём свободной VRAM поддерживаемых GPU."""
    return sum(
        gpu.memory_free_mb or 0
        for gpu in hardware.gpu
        if gpu.vendor == "nvidia"
    ) * 1024**2


def _has_enough_disk(
    hardware: HardwareProfile,
    required_bytes: int,
) -> bool:
    """Проверяет наличие диска с достаточным свободным местом."""
    return any(
        storage.free_bytes >= required_bytes
        for storage in hardware.storage
    )


def _get_execution_mode(
    required_memory_bytes: int,
    available_ram_bytes: int,
    available_vram_bytes: int,
) -> str:
    """Определяет потенциальный способ размещения модели."""
    # Оставляем запас для Windows, фоновых процессов и самого приложения.
    ram_budget = max(0, available_ram_bytes - int(1.5 * GIB))
    vram_budget = max(0, available_vram_bytes - int(1.0 * GIB))

    if required_memory_bytes <= vram_budget:
        return "gpu"

    if required_memory_bytes <= ram_budget:
        return "cpu"

    if required_memory_bytes <= ram_budget + vram_budget:
        return "hybrid"

    return "insufficient"


def recommend_model(
    hardware: HardwareProfile,
) -> list[ModelRecommendation]:
    """Формирует рекомендации с учётом доступных ресурсов компьютера."""
    available_ram = hardware.memory.available_bytes
    available_vram = _get_available_vram(hardware)

    candidates = [
        _ModelCandidate(
            profile="Компактная модель",
            parameter_range="1B–2B",
            memory_gb=2.0,
            disk_gb=3.0,
        ),
        _ModelCandidate(
            profile="Производительность",
            parameter_range="3B–4B",
            memory_gb=4.0,
            disk_gb=5.5,
        ),
        _ModelCandidate(
            profile="Баланс качества",
            parameter_range="7B–8B",
            memory_gb=7.5,
            disk_gb=9.5,
        ),
        _ModelCandidate(
            profile="Повышенное качество",
            parameter_range="12B–14B",
            memory_gb=12.5,
            disk_gb=16.0,
        ),
    ]

    recommendations = []

    for candidate in candidates:
        required_bytes = int(candidate.memory_gb * GIB)
        required_disk_bytes = int(candidate.disk_gb * GIB)

        execution_mode = _get_execution_mode(
            required_memory_bytes=required_bytes,
            available_ram_bytes=available_ram,
            available_vram_bytes=available_vram,
        )

        has_disk = _has_enough_disk(
            hardware,
            required_disk_bytes,
        )

        warnings = []

        if execution_mode == "gpu":
            explanation = (
                "Предварительно подходит для размещения в видеопамяти."
            )

        elif execution_mode == "cpu":
            explanation = (
                "Предварительно подходит для запуска с использованием "
                "оперативной памяти. Скорость зависит от процессора."
            )

        elif execution_mode == "hybrid":
            explanation = (
                "Может потребоваться распределение модели между "
                "оперативной и видеопамятью. Это зависит от возможностей "
                "выбранного вычислительного движка."
            )

            warnings.append(
                "Гибридное размещение пока нельзя считать гарантированным."
            )

        else:
            explanation = (
                "По текущему запасу памяти модель не рекомендуется."
            )

            warnings.append(
                "Доступной памяти может быть недостаточно."
            )

        if not has_disk:
            warnings.append(
                "На доступных дисках недостаточно свободного места "
                "для предполагаемого размера модели."
            )

        if hardware.cpu.physical_cores < 4:
            warnings.append(
                "Небольшое количество физических ядер может ограничивать "
                "скорость вычислений на процессоре."
            )

        is_recommended = (
            execution_mode in {"gpu", "cpu"}
            and has_disk
        )

        if execution_mode == "hybrid" and has_disk:
            warnings.append(
                "Рассматривать этот вариант стоит после проверки "
                "поддержки распределения слоёв в выбранном backend."
            )

        recommendations.append(
            ModelRecommendation(
                profile=candidate.profile,
                parameter_range=candidate.parameter_range,
                preferred_quantization="Q4",
                estimated_memory_gb=candidate.memory_gb,
                explanation=explanation,
                execution_mode=execution_mode,
                required_disk_gb=candidate.disk_gb,
                is_recommended=is_recommended,
                warnings=warnings,
            )
        )

    return recommendations
