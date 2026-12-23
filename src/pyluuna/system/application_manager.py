"""Управление запуском приложений Windows."""

import subprocess
import sys
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ApplicationInfo:
    """Описание доступного приложения."""

    application_id: str
    name: str
    executable: str


class ApplicationManager:
    """Запускает приложения из заранее определённого списка."""

    def __init__(self) -> None:
        self._applications = {
            "task_manager": ApplicationInfo(
                application_id="task_manager",
                name="Диспетчер задач",
                executable="taskmgr.exe",
            ),
            "notepad": ApplicationInfo(
                application_id="notepad",
                name="Блокнот",
                executable="notepad.exe",
            ),
            "calculator": ApplicationInfo(
                application_id="calculator",
                name="Калькулятор",
                executable="calc.exe",
            ),
            "explorer": ApplicationInfo(
                application_id="explorer",
                name="Проводник",
                executable="explorer.exe",
            ),
            "paint": ApplicationInfo(
                application_id="paint",
                name="Paint",
                executable="mspaint.exe",
            ),
        }

    def get_applications(self) -> list[ApplicationInfo]:
        """Возвращает список доступных приложений."""

        return list(self._applications.values())

    def get_application(
        self,
        application_id: str,
    ) -> ApplicationInfo | None:
        """Возвращает приложение по идентификатору."""

        return self._applications.get(application_id)

    def open_application(self, application_id: str) -> int:
        """Запускает приложение из разрешённого списка."""

        if sys.platform != "win32":
            raise OSError("Эта функция доступна только в Windows.")

        application = self.get_application(application_id)

        if application is None:
            raise ValueError(
                f"Неизвестное приложение: {application_id}"
            )

        process = subprocess.Popen(
            [application.executable],
            shell=False,
            close_fds=True,
        )

        return process.pid
