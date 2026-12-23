"""Предварительная оценка совместимости моделей с оборудованием."""

from dataclasses import dataclass
from enum import StrEnum

from pyluuna.ai.model_registry import ModelInfo
from pyluuna.hardware.scanner import HardwareProfile

GIB = 1024**3

# Запас памяти для ОС, фоновых процессов и вычислительного движка.
RAM_RESERVE_BYTES = int(1.5 * GIB)
VRAM_RESERVE_BYTES = int(1.0 * GIB)

# Приблизительный резерв на контекст. Реальное значение зависит
# от архитектуры модели, количества слоёв и параметров KV-кэша.
CONTEXT_MEMORY_PER_TOKEN = 64 * 1024

# Дополнительная память на работу вычислительного движка.
RUNTIME_OVERHEAD_BYTES = int(0.5 * GIB)

# Запас на служебные структуры и особенности загрузки модели.
MODEL_MEMORY_MULTIPLIER = 1.15


class CompatibilityStatus(StrEnum):
    """Результаты предварительной оценки."""

    GOOD = "good"
    LIMITED = "limited"
    INSUFFICIENT = "insufficient"
    UNKNOWN = "unknown"


class ExecutionMode(StrEnum):
    """Предполагаемый режим выполнения модели."""

    GPU = "gpu"
    CPU = "cpu"
    HYBRID = "hybrid"
    UNKNOWN = "unknown"
    NONE = "none"


@dataclass(slots=True)
class CompatibilityReport:
    """Результат предварительной оценки модели."""

    model_id: str
    status: CompatibilityStatus
    execution_mode: ExecutionMode

    estimated_memory_bytes: int
    estimated_context_memory_bytes: int

    available_ram_bytes: int
    available_vram_bytes: int

    can_use_gpu: bool
    can_use_cpu: bool
    can_use_hybrid: bool | None

    messages: list[str]


def _get_available_vram(hardware: HardwareProfile) -> int:
    """Определяет доступную видеопамять поддерживаемых NVIDIA GPU."""
    return sum(
        gpu.memory_free_mb or 0
        for gpu in hardware.gpu
        if gpu.vendor == "nvidia"
    ) * 1024**2


def _estimate_memory(
    model_size_bytes: int,
    context_tokens: int,
) -> tuple[int, int]:
    """Оценивает потребление памяти моделью и её контекстом."""
    model_memory = int(
        model_size_bytes * MODEL_MEMORY_MULTIPLIER
    )

    context_memory = (
        context_tokens * CONTEXT_MEMORY_PER_TOKEN
    )

    total_memory = (
        model_memory
        + context_memory
        + RUNTIME_OVERHEAD_BYTES
    )

    return total_memory, context_memory


def check_compatibility(
    model: ModelInfo,
    hardware: HardwareProfile,
    context_tokens: int = 4096,
    gpu_offload_supported: bool | None = None,
) -> CompatibilityReport:
    """Оценивает возможность запуска модели на данном компьютере.

    Поддержка GPU-offload:
    - True: выбранный движок поддерживает распределение модели.
    - False: выбранный движок не поддерживает распределение модели.
    - None: возможности движка ещё неизвестны.

    Результат является предварительной оценкой и не заменяет
    фактический пробный запуск модели.
    """
    available_ram = hardware.memory.available_bytes
    available_vram = _get_available_vram(hardware)

    if model.size_bytes <= 0 or context_tokens <= 0:
        return CompatibilityReport(
            model_id=model.id,
            status=CompatibilityStatus.UNKNOWN,
            execution_mode=ExecutionMode.UNKNOWN,
            estimated_memory_bytes=0,
            estimated_context_memory_bytes=0,
            available_ram_bytes=available_ram,
            available_vram_bytes=available_vram,
            can_use_gpu=False,
            can_use_cpu=False,
            can_use_hybrid=None,
            messages=[
                "Недостаточно данных для оценки модели или контекста."
            ],
        )

    estimated_memory, context_memory = _estimate_memory(
        model_size_bytes=model.size_bytes,
        context_tokens=context_tokens,
    )

    ram_budget = max(
        0,
        available_ram - RAM_RESERVE_BYTES,
    )

    vram_budget = max(
        0,
        available_vram - VRAM_RESERVE_BYTES,
    )

    can_use_gpu = estimated_memory <= vram_budget
    can_use_cpu = estimated_memory <= ram_budget

    combined_budget = ram_budget + vram_budget
    combined_memory_available = estimated_memory <= combined_budget

    can_use_hybrid: bool | None

    if gpu_offload_supported is True:
        can_use_hybrid = (
            combined_memory_available
            and not can_use_gpu
            and not can_use_cpu
        )
    elif gpu_offload_supported is False:
        can_use_hybrid = False
    else:
        can_use_hybrid = None

    messages = [
        "Оценка учитывает размер файла, примерный резерв "
        "на контекст и дополнительные расходы движка.",
        "Фактическое потребление памяти зависит от архитектуры модели, "
        "квантования, контекста и выбранного backend.",
    ]

    if can_use_gpu:
        status = CompatibilityStatus.GOOD
        execution_mode = ExecutionMode.GPU

        messages.insert(
            0,
            "Модель предварительно помещается в доступную видеопамять.",
        )

    elif can_use_cpu:
        status = CompatibilityStatus.LIMITED
        execution_mode = ExecutionMode.CPU

        messages.insert(
            0,
            "Модель предварительно помещается в оперативную память. "
            "Скорость работы может быть ниже, чем при использовании GPU.",
        )

    elif can_use_hybrid:
        status = CompatibilityStatus.LIMITED
        execution_mode = ExecutionMode.HYBRID

        messages.insert(
            0,
            "Памяти может хватить при распределении модели между RAM "
            "и VRAM. Требуется проверка выбранного backend.",
        )

    elif (
        gpu_offload_supported is None
        and combined_memory_available
    ):
        status = CompatibilityStatus.UNKNOWN
        execution_mode = ExecutionMode.UNKNOWN

        messages.insert(
            0,
            "Общего объёма доступной памяти может хватить, но поддержка "
            "гибридного размещения выбранным движком неизвестна.",
        )

    else:
        status = CompatibilityStatus.INSUFFICIENT
        execution_mode = ExecutionMode.NONE

        messages.insert(
            0,
            "Доступной памяти недостаточно для предполагаемого "
            "режима запуска модели.",
        )

    if not available_vram:
        messages.append(
            "Поддерживаемая видеопамять не обнаружена."
        )

    return CompatibilityReport(
        model_id=model.id,
        status=status,
        execution_mode=execution_mode,
        estimated_memory_bytes=estimated_memory,
        estimated_context_memory_bytes=context_memory,
        available_ram_bytes=available_ram,
        available_vram_bytes=available_vram,
        can_use_gpu=can_use_gpu,
        can_use_cpu=can_use_cpu,
        can_use_hybrid=can_use_hybrid,
        messages=messages,
    )
