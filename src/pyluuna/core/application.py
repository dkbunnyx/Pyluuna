import sys

from PySide6.QtWidgets import QApplication


def create_application(
    arguments: list[str] | None = None,
) -> QApplication:
    """Создаёт и настраивает приложение Qt."""

    if arguments is None:
        arguments = sys.argv

    application = QApplication.instance()

    if application is None:
        application = QApplication(arguments)

    application.setApplicationName("Pyluuna")
    application.setOrganizationName("Pyluuna")
    application.setApplicationVersion("0.1.0")
    application.setStyle("Fusion")
    application.setQuitOnLastWindowClosed(True)

    return application
