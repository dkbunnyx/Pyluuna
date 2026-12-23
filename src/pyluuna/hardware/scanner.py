"""Сбор информации об оборудовании компьютера."""

import platform
import shutil
import subprocess
from dataclasses import dataclass, field

import psutil


@dataclass(slots=True)
class CPUInfo:
    """Информация о процессоре."""

    name: str
    physical_cores: int
    logical_cores: int
    frequency_mhz: float | None


@dataclass(slots=True)
class GPUInfo:
    """Информация о видеокарте."""

    name: str
    vendor: str
    memory_total_mb: int | None
    memory_free_mb: int | None
    source: str


@dataclass(slots=True)
class MemoryInfo:
    """Информация об оперативной памяти."""

    total_bytes: int
    available_bytes: int
    used_bytes: int


@dataclass(slots=True)
class StorageInfo:
    """Информация о диске."""

    mountpoint: str
    total_bytes: int
    free_bytes: int


@dataclass(slots=True)
class HardwareProfile:
    """Общий профиль оборудования компьютера."""

    cpu: CPUInfo
    gpu: list[GPUInfo]
    memory: MemoryInfo
    storage: list[StorageInfo] = field(default_factory=list)


def _get_cpu_name() -> str:
    """Получает название процессора из системной информации Windows."""
    if platform.system() == "Windows":
        import winreg
        registry_path = (
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        )

        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                registry_path,
            ) as registry_key:
                name, _ = winreg.QueryValueEx(
                    registry_key,
                    "ProcessorNameString",
                )

                if isinstance(name, str) and name.strip():
                    return " ".join(name.split())

        except (OSError, PermissionError):
            pass

    processor_name = platform.processor().strip()

    if processor_name:
        return processor_name

    return "Неизвестный процессор"


def _scan_cpu() -> CPUInfo:
    """Определяет характеристики процессора."""
    frequency = psutil.cpu_freq()

    return CPUInfo(
        name=_get_cpu_name(),
        physical_cores=psutil.cpu_count(logical=False) or 1,
        logical_cores=psutil.cpu_count(logical=True) or 1,
        frequency_mhz=frequency.max if frequency else None,
    )


def _scan_gpu() -> list[GPUInfo]:
    """Получает сведения о видеокартах через NVIDIA SMI."""
    executable = shutil.which("nvidia-smi")

    if executable is None:
        return [
            GPUInfo(
                name="Видеокарта не определена",
                vendor="unknown",
                memory_total_mb=None,
                memory_free_mb=None,
                source="unavailable",
            )
        ]

    command = [
        executable,
        "--query-gpu=name,memory.total,memory.free",
        "--format=csv,noheader,nounits",
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )

    except (OSError, subprocess.TimeoutExpired):
        return [
            GPUInfo(
                name="Не удалось определить NVIDIA GPU",
                vendor="nvidia",
                memory_total_mb=None,
                memory_free_mb=None,
                source="nvidia-smi",
            )
        ]

    if result.returncode != 0:
        return [
            GPUInfo(
                name="Не удалось определить NVIDIA GPU",
                vendor="nvidia",
                memory_total_mb=None,
                memory_free_mb=None,
                source="nvidia-smi",
            )
        ]

    devices = []

    for line in result.stdout.splitlines():
        parts = [part.strip() for part in line.split(",")]

        if len(parts) != 3:
            continue

        try:
            total_memory = int(parts[1])
            free_memory = int(parts[2])
        except ValueError:
            continue

        devices.append(
            GPUInfo(
                name=parts[0],
                vendor="nvidia",
                memory_total_mb=total_memory,
                memory_free_mb=free_memory,
                source="nvidia-smi",
            )
        )

    return devices or [
        GPUInfo(
            name="Видеокарта не определена",
            vendor="unknown",
            memory_total_mb=None,
            memory_free_mb=None,
            source="unavailable",
        )
    ]


def _scan_memory() -> MemoryInfo:
    """Определяет состояние оперативной памяти."""
    memory = psutil.virtual_memory()

    return MemoryInfo(
        total_bytes=memory.total,
        available_bytes=memory.available,
        used_bytes=memory.used,
    )


def _scan_storage() -> list[StorageInfo]:
    """Собирает сведения о доступных локальных дисках."""
    result = []

    for partition in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(partition.mountpoint)
        except (PermissionError, OSError):
            continue

        result.append(
            StorageInfo(
                mountpoint=partition.mountpoint,
                total_bytes=usage.total,
                free_bytes=usage.free,
            )
        )

    return result


def scan_hardware() -> HardwareProfile:
    """Выполняет полный сбор характеристик компьютера."""
    return HardwareProfile(
        cpu=_scan_cpu(),
        gpu=_scan_gpu(),
        memory=_scan_memory(),
        storage=_scan_storage(),
    )
