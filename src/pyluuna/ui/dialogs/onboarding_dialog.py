from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from pyluuna.ai.personality import PersonalityMode
from pyluuna.settings.manager import SettingsManager
from pyluuna.utils.paths import get_default_paths


class OnboardingDialog(QDialog):
    """Мастер первоначальной настройки приложения Pyluuna."""

    def __init__(self, settings_manager: SettingsManager) -> None:
        super().__init__()

        self.settings_manager = settings_manager
        self.default_paths = get_default_paths()

        saved_paths = settings_manager.get("storage", "paths", {})
        if not isinstance(saved_paths, dict):
            saved_paths = {}

        saved_mode = settings_manager.get(
            "personality",
            "mode",
            PersonalityMode.PYLUUNA.value,
        )

        self.result_settings = {
            "storage": {
                "paths": dict(self.default_paths),
            },
            "personality": {
                "mode": saved_mode,
                "initial_profile_pending": True,
                "profile_messages_target": 10,
            },
        }

        self.path_inputs: dict[str, QLineEdit] = {}
        self.personality_group = QButtonGroup(self)

        self.setWindowTitle("Первоначальная настройка Pyluuna")
        self.setMinimumSize(680, 500)
        self.setModal(True)

        self._setup_interface(saved_paths, saved_mode)
        self._show_step()

    def _setup_interface(
        self,
        saved_paths: dict,
        saved_mode: str,
    ) -> None:
        """Создаёт интерфейс мастера настройки."""
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(32, 28, 32, 24)
        root_layout.setSpacing(18)

        self.step_label = QLabel()
        self.step_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.step_label.setStyleSheet(
            "color: #999999; font-size: 12px;"
        )
        root_layout.addWidget(self.step_label)

        self.pages = QStackedWidget()
        root_layout.addWidget(self.pages, 1)

        self.pages.addWidget(self._create_welcome_page())

        self.pages.addWidget(
            self._create_storage_page(
                "chats",
                "История чатов",
                (
                    "Выберите папку, в которой будут храниться Ваши чаты. "
                    "Вы сможете изменить расположение в настройках приложения."
                ),
                saved_paths,
            )
        )

        self.pages.addWidget(
            self._create_storage_page(
                "memory",
                "Долгосрочная память",
                (
                    "В этой папке будут храниться важные сведения, "
                    "которые система памяти будет извлекать из Ваших "
                    "разговоров для последующего использования.\n\n"
                    "Данные долгосрочной памяти хранятся на Вашем "
                    "компьютере и не передаются на внешние серверы."
                ),
                saved_paths,
            )
        )

        self.pages.addWidget(
            self._create_storage_page(
                "files",
                "Библиотека файлов",
                (
                    "Выберите папку для хранения документов и других "
                    "файлов, добавляемых в библиотеку Pyluuna."
                ),
                saved_paths,
            )
        )

        self.pages.addWidget(self._create_personality_page(saved_mode))

        navigation_layout = QHBoxLayout()

        self.back_button = QPushButton("Назад")
        self.back_button.clicked.connect(self._go_back)
        navigation_layout.addWidget(self.back_button)

        navigation_layout.addStretch()

        self.skip_button = QPushButton("Пропустить")
        self.skip_button.clicked.connect(self._skip_step)
        navigation_layout.addWidget(self.skip_button)

        self.next_button = QPushButton("Далее")
        self.next_button.setDefault(True)
        self.next_button.clicked.connect(self._go_forward)
        navigation_layout.addWidget(self.next_button)

        root_layout.addLayout(navigation_layout)

        self.setStyleSheet(
            """
            QDialog {
                background-color: #202020;
                color: #eeeeee;
            }

            QLabel {
                color: #eeeeee;
            }

            QPushButton {
                min-width: 100px;
                min-height: 34px;
                padding: 4px 12px;
                border: 1px solid #454545;
                border-radius: 6px;
                background-color: #303030;
                color: #eeeeee;
            }

            QPushButton:hover {
                background-color: #404040;
            }

            QPushButton:disabled {
                color: #777777;
                background-color: #282828;
            }

            QLineEdit {
                min-height: 34px;
                padding: 4px 8px;
                border: 1px solid #454545;
                border-radius: 5px;
                background-color: #292929;
                color: #eeeeee;
            }

            QRadioButton {
                spacing: 8px;
                padding: 6px;
                color: #eeeeee;
            }
            """
        )

    def _create_welcome_page(self) -> QWidget:
        """Создаёт приветственный экран."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 35, 24, 35)
        layout.setSpacing(18)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        logo = QLabel("Pyluuna")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet(
            "font-size: 36px; font-weight: 600; color: #ffffff;"
        )
        layout.addWidget(logo)

        slogan = QLabel("Your Personal Local AI")
        slogan.setAlignment(Qt.AlignmentFlag.AlignCenter)
        slogan.setStyleSheet(
            "font-size: 13px; color: #999999;"
        )
        layout.addWidget(slogan)

        greeting = QLabel(
            "Привет! Я Pyluuna — Ваш персональный локальный "
            "ИИ-ассистент.\n\n"
            "Давайте познакомимся и настроим приложение так, "
            "чтобы Вам было удобно со мной работать.\n\n"
        )
        greeting.setAlignment(Qt.AlignmentFlag.AlignCenter)
        greeting.setWordWrap(True)
        greeting.setStyleSheet(
            "font-size: 15px; line-height: 1.5; color: #dddddd;"
        )
        layout.addWidget(greeting)

        return page

    def _create_storage_page(
        self,
        category: str,
        title: str,
        description: str,
        saved_paths: dict,
    ) -> QWidget:
        """Создаёт страницу выбора расположения данных."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(16)

        title_label = QLabel(title)
        title_label.setStyleSheet(
            "font-size: 23px; font-weight: 600;"
        )
        layout.addWidget(title_label)

        description_label = QLabel(description)
        description_label.setWordWrap(True)
        description_label.setStyleSheet(
            "font-size: 14px; color: #bbbbbb;"
        )
        layout.addWidget(description_label)

        layout.addSpacing(12)

        path_label = QLabel("Расположение папки:")
        layout.addWidget(path_label)

        path_layout = QHBoxLayout()

        path_input = QLineEdit()
        path_input.setPlaceholderText("Выберите папку")

        current_path = saved_paths.get(
            category,
            self.default_paths[category],
        )
        path_input.setText(str(current_path))

        self.path_inputs[category] = path_input
        path_layout.addWidget(path_input, 1)

        browse_button = QPushButton("Обзор...")
        browse_button.clicked.connect(
            lambda checked=False, key=category: self._browse_directory(key)
        )
        path_layout.addWidget(browse_button)

        layout.addLayout(path_layout)

        default_button = QPushButton("Использовать расположение по умолчанию")
        default_button.clicked.connect(
            lambda checked=False, key=category: self._set_default_path(key)
        )
        default_button.setMinimumWidth(240)
        default_button.setMaximumWidth(300)
        layout.addWidget(default_button)

        layout.addStretch()

        return page

    def _create_personality_page(self, saved_mode: str) -> QWidget:
        """Создаёт страницу выбора характера ассистента."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(16)

        title = QLabel("Характер")
        title.setStyleSheet(
            "font-size: 23px; font-weight: 600;"
        )
        layout.addWidget(title)

        description = QLabel(
            "Выберите предпочтительный стиль общения. "
            "Некоторые параметры можно будет изменить позднее "
            "в настройках приложения."
        )
        description.setWordWrap(True)
        description.setStyleSheet(
            "font-size: 14px; color: #bbbbbb;"
        )
        layout.addWidget(description)

        layout.addSpacing(12)

        options = [
            (
                PersonalityMode.PYLUUNA.value,
                "Собственный характер Pyluuna",
                (
                    "Pyluuna будет постепенно формировать собственный "
                    "профиль общения на основе первых 5–10 сообщений."
                ),
            ),
            (
                PersonalityMode.CUSTOM.value,
                "Настраиваемый характер",
                (
                    "Вы сможете самостоятельно настроить стиль общения "
                    "и поведение ассистента."
                ),
            ),
            (
                PersonalityMode.NEUTRAL.value,
                "Нейтральное поведение",
                (
                    "Сдержанный и объективный стиль общения "
                    "без выраженных особенностей характера."
                ),
            ),
        ]

        selected_mode = saved_mode
        valid_modes = {option[0] for option in options}

        if selected_mode not in valid_modes:
            selected_mode = PersonalityMode.PYLUUNA.value

        for mode, option_title, option_description in options:
            radio = QRadioButton(option_title)
            radio.setProperty("mode", mode)
            radio.setChecked(mode == selected_mode)
            self.personality_group.addButton(radio)

            layout.addWidget(radio)

            description_label = QLabel(option_description)
            description_label.setWordWrap(True)
            description_label.setContentsMargins(28, 0, 0, 8)
            description_label.setStyleSheet(
                "font-size: 12px; color: #999999;"
            )
            layout.addWidget(description_label)

        layout.addStretch()

        return page

    def _browse_directory(self, category: str) -> None:
        """Открывает диалог выбора папки."""
        current_path = self.path_inputs[category].text().strip()

        if not current_path:
            current_path = self.default_paths[category]

        directory = QFileDialog.getExistingDirectory(
            self,
            "Выберите папку",
            str(current_path),
        )

        if directory:
            self.path_inputs[category].setText(directory)

    def _set_default_path(self, category: str) -> None:
        """Возвращает стандартное расположение выбранной категории."""
        self.path_inputs[category].setText(
            str(self.default_paths[category])
        )

    def _show_step(self) -> None:
        """Обновляет индикатор этапа и состояние кнопок."""
        index = self.pages.currentIndex()

        if index == 0:
            self.step_label.setText("Добро пожаловать")
        else:
            self.step_label.setText(f"Шаг {index} из 4")

        self.back_button.setEnabled(index > 0)

        self.skip_button.setVisible(1 <= index <= 3)

        if index == self.pages.count() - 1:
            self.next_button.setText("Завершить")
        else:
            self.next_button.setText("Далее")

    def _go_back(self) -> None:
        """Возвращает пользователя на предыдущий этап."""
        index = self.pages.currentIndex()

        if index > 0:
            self.pages.setCurrentIndex(index - 1)
            self._show_step()

    def _skip_step(self) -> None:
        """Пропускает этап выбора расположения с настройками по умолчанию."""
        index = self.pages.currentIndex()
        categories = ["chats", "memory", "files"]

        if 1 <= index <= 3:
            category = categories[index - 1]
            self._set_default_path(category)

        self._go_forward()

    def _go_forward(self) -> None:
        """Переходит к следующему этапу или завершает настройку."""
        index = self.pages.currentIndex()

        if index < self.pages.count() - 1:
            self.pages.setCurrentIndex(index + 1)
            self._show_step()
            return

        for category, path_input in self.path_inputs.items():
            selected_path = path_input.text().strip()

            if not selected_path:
                selected_path = self.default_paths[category]

            self.result_settings["storage"]["paths"][category] = str(
                Path(selected_path).expanduser()
            )

        selected_button = self.personality_group.checkedButton()

        if selected_button is not None:
            self.result_settings["personality"]["mode"] = (
                selected_button.property("mode")
            )

        self.accept()

    def get_result(self) -> dict:
        """Возвращает выбранные параметры первоначальной настройки."""
        return self.result_settings
