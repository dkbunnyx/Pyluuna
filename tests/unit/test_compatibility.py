"""Тесты предварительной оценки совместимости моделей."""

from pyluuna.ai.compatibility import (
    CompatibilityStatus,
    ExecutionMode,
    check_compatibility,
)
from pyluuna.ai.model_registry import ModelFormat, ModelInfo
from pyluuna.hardware.scanner import (
    CPUInfo,
    GPUInfo,
    HardwareProfile,
    MemoryInfo,
)


def create_model(size_bytes: int = 1024**3) -> ModelInfo:
    """Создаёт тестовую модель."""
    return ModelInfo(
        id="test:model",
        name="Test Model",
        format=ModelFormat.GGUF,
        size_bytes=size_bytes,
    )


def create_hardware(
    ram_gb: float,
    vram_gb: float,
) -> HardwareProfile:
    """Создаёт тестовую конфигурацию оборудования."""
    return HardwareProfile(
        cpu=CPUInfo(
            name="Test CPU",
            physical_cores=8,
            logical_cores=16,
            frequency_mhz=3000.0,
        ),
        gpu=[
            GPUInfo(
                name="Test GPU",
                vendor="nvidia",
                memory_total_mb=int(vram_gb * 1024),
                memory_free_mb=int(vram_gb * 1024),
                source="test",
            )
        ],
        memory=MemoryInfo(
            total_bytes=int(ram_gb * 1024**3),
            available_bytes=int(ram_gb * 1024**3),
            used_bytes=0,
        ),
    )


def test_model_fits_gpu_memory() -> None:
    """Проверяет модель, которая помещается в VRAM."""
    report = check_compatibility(
        create_model(),
        create_hardware(ram_gb=2, vram_gb=5),
    )

    assert report.status == CompatibilityStatus.GOOD
    assert report.execution_mode == ExecutionMode.GPU
    assert report.can_use_gpu is True


def test_model_fits_cpu_memory() -> None:
    """Проверяет модель, которая помещается в RAM."""
    report = check_compatibility(
        create_model(),
        create_hardware(ram_gb=5, vram_gb=0),
    )

    assert report.status == CompatibilityStatus.LIMITED
    assert report.execution_mode == ExecutionMode.CPU
    assert report.can_use_cpu is True


def test_hybrid_support_is_unknown() -> None:
    """Проверяет неизвестную поддержку гибридного размещения."""
    report = check_compatibility(
        create_model(),
        create_hardware(ram_gb=3, vram_gb=2),
    )

    assert report.status == CompatibilityStatus.UNKNOWN
    assert report.execution_mode == ExecutionMode.UNKNOWN
    assert report.can_use_hybrid is None


def test_hybrid_execution_is_supported() -> None:
    """Проверяет гибридное размещение при поддержке backend."""
    report = check_compatibility(
        create_model(),
        create_hardware(ram_gb=3, vram_gb=2),
        gpu_offload_supported=True,
    )

    assert report.status == CompatibilityStatus.LIMITED
    assert report.execution_mode == ExecutionMode.HYBRID
    assert report.can_use_hybrid is True


def test_model_does_not_fit_available_memory() -> None:
    """Проверяет модель, которой не хватает доступной памяти."""
    report = check_compatibility(
        create_model(),
        create_hardware(ram_gb=2, vram_gb=1),
        gpu_offload_supported=True,
    )

    assert report.status == CompatibilityStatus.INSUFFICIENT
    assert report.execution_mode == ExecutionMode.NONE


def test_invalid_model_size_returns_unknown() -> None:
    """Проверяет обработку модели с некорректным размером."""
    report = check_compatibility(
        create_model(size_bytes=0),
        create_hardware(ram_gb=16, vram_gb=8),
    )

    assert report.status == CompatibilityStatus.UNKNOWN
    assert report.execution_mode == ExecutionMode.UNKNOWN
