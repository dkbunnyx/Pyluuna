from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QFont, QTextCursor
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTextBrowser,
    QToolButton,
    QVBoxLayout,
    QWidget,
)


class MainWindow(QMainWindow):
    """Главное окно приложения Pyluuna."""

    def __init__(self) -> None:
        super().__init__()

        self.setWindowTitle("Pyluuna - your personal local AI")
        self.resize(1200, 800)
        self.setMinimumSize(900, 600)

        self._welcome_index = 0
        self._active_chat_item = None

        self._welcome_messages = [
            "С чего начнём?",
            "О чём поговорим сегодня?",
            "Чем могу помочь?",
            "Что будем создавать?",
            "Я готова. Твоя очередь!",
        ]

        self._setup_interface()
        self._show_welcome()

    def _setup_interface(self) -> None:
        """Создаёт основной интерфейс приложения."""

        central_widget = QWidget()
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Левая боковая панель.
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(250)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(16, 20, 16, 16)
        sidebar_layout.setSpacing(16)

        # Логотип и меню приложения.
        self.logo_button = QToolButton()
        self.logo_button.setText("Pyluuna")
        self.logo_button.setObjectName("logoButton")
        self.logo_button.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextOnly
        )
        self.logo_button.setPopupMode(
            QToolButton.ToolButtonPopupMode.InstantPopup
        )

        self._create_logo_menu()

        # Список чатов.
        chats_label = QLabel("Ваши чаты")
        chats_label.setObjectName("sectionLabel")

        self.chat_list = QListWidget()
        self.chat_list.setObjectName("chatList")
        self.chat_list.setFrameShape(QFrame.Shape.NoFrame)

        sidebar_layout.addWidget(self.logo_button)
        sidebar_layout.addWidget(chats_label)
        sidebar_layout.addWidget(self.chat_list, stretch=1)

        # Правая область приложения.
        self.chat_pages = QStackedWidget()
        self.chat_pages.setObjectName("chatPages")

        self._create_welcome_page()
        self._create_conversation_page()

        self.chat_pages.addWidget(self.welcome_page)
        self.chat_pages.addWidget(self.conversation_page)

        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.chat_pages, stretch=1)

        self.setCentralWidget(central_widget)

        self._apply_styles()

    def _create_logo_menu(self) -> None:
        """Создаёт меню, открывающееся при нажатии на логотип."""

        menu = QMenu(self)

        new_chat_action = QAction("Новый чат", self)
        settings_action = QAction("Настройки", self)
        memory_action = QAction("Память", self)
        library_action = QAction("Библиотека файлов", self)

        new_chat_action.triggered.connect(self._new_chat)
        settings_action.triggered.connect(
            lambda: self._show_placeholder("Настройки")
        )
        memory_action.triggered.connect(
            lambda: self._show_placeholder("Память")
        )
        library_action.triggered.connect(
            lambda: self._show_placeholder("Библиотека файлов")
        )

        menu.addAction(new_chat_action)
        menu.addSeparator()
        menu.addAction(settings_action)
        menu.addAction(memory_action)
        menu.addAction(library_action)

        self.logo_button.setMenu(menu)

    def _create_welcome_page(self) -> None:
        """Создаёт экран нового чата."""

        self.welcome_page = QWidget()
        layout = QVBoxLayout(self.welcome_page)

        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(20)

        layout.addStretch(1)

        self.welcome_label = QLabel()
        self.welcome_label.setObjectName("welcomeLabel")
        self.welcome_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        welcome_font = QFont()
        welcome_font.setPointSize(25)
        welcome_font.setBold(True)
        self.welcome_label.setFont(welcome_font)

        layout.addWidget(self.welcome_label)

        # Поле ввода будет находиться по центру нового чата.
        self.input_frame = self._create_input_frame()
        layout.addWidget(self.input_frame)

        layout.addStretch(1)

    def _create_conversation_page(self) -> None:
        """Создаёт экран активного диалога."""

        self.conversation_page = QWidget()
        layout = QVBoxLayout(self.conversation_page)

        layout.setContentsMargins(32, 24, 32, 20)
        layout.setSpacing(16)

        self.chat_view = QTextBrowser()
        self.chat_view.setObjectName("chatView")
        self.chat_view.setFrameShape(QFrame.Shape.NoFrame)
        self.chat_view.setOpenExternalLinks(True)

        layout.addWidget(self.chat_view, stretch=1)

        # После первого сообщения поле ввода перемещается сюда.
        # Сам виджет остаётся тем же самым.

    def _create_input_frame(self) -> QFrame:
        """Создаёт поле ввода и кнопку отправки."""

        input_frame = QFrame()
        input_frame.setObjectName("inputFrame")

        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(12, 8, 12, 8)
        input_layout.setSpacing(10)

        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Напишите сообщение...")
        self.message_input.returnPressed.connect(self._send_message)

        self.send_button = QPushButton("Отправить")
        self.send_button.clicked.connect(self._send_message)

        input_layout.addWidget(self.message_input, stretch=1)
        input_layout.addWidget(self.send_button)

        return input_frame

    def _apply_styles(self) -> None:
        """Применяет цветовую схему интерфейса."""

        self.setStyleSheet("""
            QMainWindow {
                background-color: #212121;
                color: #FFFFFF;
            }

            QWidget {
                color: #FFFFFF;
                font-family: "Segoe UI";
                font-size: 14px;
            }

            QFrame#sidebar {
                background-color: #171717;
                border-right: 1px solid #303030;
            }

            QToolButton#logoButton {
                background-color: transparent;
                border: none;
                border-radius: 8px;
                padding: 8px;
                text-align: left;
                font-size: 22px;
                font-weight: bold;
            }

            QToolButton#logoButton:hover {
                background-color: #303030;
            }

            QMenu {
                background-color: #252525;
                border: 1px solid #444444;
                padding: 6px;
            }

            QMenu::item {
                padding: 9px 24px;
                border-radius: 5px;
            }

            QMenu::item:selected {
                background-color: #404040;
            }

            QLabel#sectionLabel {
                color: #999999;
                font-size: 12px;
                font-weight: bold;
            }

            QListWidget#chatList {
                background-color: transparent;
                border: none;
                outline: none;
            }

            QListWidget::item {
                padding: 10px;
                border-radius: 7px;
            }

            QListWidget::item:selected {
                background-color: #343434;
            }

            QLabel#welcomeLabel {
                color: #FFFFFF;
                font-size: 25px;
                font-weight: bold;
            }

            QTextBrowser#chatView {
                background-color: transparent;
                border: none;
                font-size: 15px;
            }

            QFrame#inputFrame {
                background-color: #303030;
                border: 1px solid #454545;
                border-radius: 14px;
            }

            QLineEdit {
                background-color: transparent;
                border: none;
                padding: 8px;
                color: #FFFFFF;
            }

            QPushButton {
                background-color: #424242;
                border: none;
                border-radius: 9px;
                padding: 10px 16px;
            }

            QPushButton:hover {
                background-color: #555555;
            }
        """)

    def _show_welcome(self) -> None:
        """Показывает приветствие для нового чата."""

        message = self._welcome_messages[self._welcome_index]
        self.welcome_label.setText(message)

        self.chat_pages.setCurrentWidget(self.welcome_page)

        self.message_input.clear()
        self.message_input.setFocus()

    def _add_message(self, author: str, message: str) -> None:
        """Добавляет сообщение в историю переписки."""

        cursor = self.chat_view.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)

        cursor.insertText(f"{author}:\n{message}\n\n")

        self.chat_view.setTextCursor(cursor)
        self.chat_view.ensureCursorVisible()

    def _send_message(self) -> None:
        """Обрабатывает отправку сообщения."""

        message = self.message_input.text().strip()

        if not message:
            return

        # При первом сообщении переключаемся на экран диалога.
        if self.chat_pages.currentWidget() == self.welcome_page:
            self.welcome_page.layout().removeWidget(self.input_frame)
            self.conversation_page.layout().addWidget(self.input_frame)

            self.chat_view.clear()
            self.chat_pages.setCurrentWidget(self.conversation_page)

        # Создаём запись в списке чатов.
        if self._active_chat_item is None:
            self.chat_list.addItem(message[:35])
            self._active_chat_item = self.chat_list.item(
                self.chat_list.count() - 1
            )
            self.chat_list.setCurrentItem(self._active_chat_item)

        self._add_message("Вы", message)
        self.message_input.clear()

        self._add_message(
            "Pyluuna",
            "Локальная ИИ-модель пока не подключена. "
            "Её подключение будет реализовано следующим этапом.",
        )

        self.message_input.setFocus()

    def _new_chat(self) -> None:
        """Создаёт новый чат и меняет приветственную надпись."""

        # Возвращаем поле ввода в центр экрана.
        self.conversation_page.layout().removeWidget(self.input_frame)
        self.welcome_page.layout().insertWidget(
            2,
            self.input_frame
        )

        self.chat_view.clear()
        self._active_chat_item = None

        # Переключаем приветственную надпись.
        self._welcome_index = (
                                      self._welcome_index + 1
                              ) % len(self._welcome_messages)

        self._show_welcome()

    def _show_placeholder(self, section: str) -> None:
        """Показывает временное сообщение о разделе."""

        QMessageBox.information(
            self,
            section,
            f"Раздел «{section}» будет реализован на следующем этапе.",
        )
