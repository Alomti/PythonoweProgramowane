from PySide6.QtCore import QStandardPaths, Qt, Signal
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QPlainTextEdit,
    QTextEdit,
    QFileDialog,
    QScrollArea
)
from PySide6.QtGui import QTextOption
from datetime import datetime
from qasync import asyncSlot
from pathlib import Path


class MessageInput(QPlainTextEdit):
    sendRequest = Signal()

    def keyPressEvent(self, event):
        if event.key() in (
            Qt.Key.Key_Return,
            Qt.Key.Key_Enter
        ) and not (
            event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        ):
            self.sendRequest.emit()
            return

        super().keyPressEvent(event)

class ChatWindow(QWidget):
    def __init__(self, aichat, parent=None):
        super().__init__(parent)
        self.desktop_path = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DesktopLocation
        )
        self.aichat = aichat
        self.files = []

        self.setup_ui()
        if self.aichat == None:
            self.btn.setEnabled(False)
        self.connect_signals()

    @asyncSlot()
    async def send_message(self):
        text = self.field.toPlainText()
        self.add_message(text, 'user')
        self.field.clear()
        print('dodano tekst użytkownika')
        self.btn.setEnabled(False)

        self.add_message(text='Generowanie odpowiedzi...', sender='model', is_info=True)
        response = await self.aichat.new_message(text, self.files)
        print('otrzymano odpowiedź')
        info = self.czat_layout.takeAt(self.czat_layout.count() - 2)
        widget = info.widget()
        if widget is not None:
            widget.deleteLater()
        self.add_message(response.response_to_client, 'model')
        print('dodano tekst modelu')
        self.btn.setEnabled(True)


    def setup_ui(self):
        self.setWindowTitle('AI Assistant')
        self.resize(700, 600)

        main_layout = QVBoxLayout()

        naglowek = QLabel(text='Ai Assistant')

        self.okno_czatu = QScrollArea()
        self.okno_czatu.setWidgetResizable(True)
        self.okno_czatu.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        czat = QWidget()
        self.czat_layout = QVBoxLayout(czat)
        self.czat_layout.addStretch()
        self.okno_czatu.setWidget(czat)


        input_window = QVBoxLayout()
        input_field = QHBoxLayout()
        filebtns_layouts = QVBoxLayout()

        self.field = MessageInput()
        self.field.setFixedHeight(self.field.fontMetrics().lineSpacing() * 6 + 20)
        self.field.setPlaceholderText('Napisz wiadomość...')

        self.filedialogbtn = QPushButton()
        self.filedialogbtn.setText('Wybierz plik')

        self.resetfilebtn = QPushButton()
        self.resetfilebtn.setText('Zresetuj wybrane pliki')

        filebtns_layouts.addWidget(self.filedialogbtn)
        filebtns_layouts.addWidget(self.resetfilebtn)
        input_field.addLayout(filebtns_layouts)
        input_field.addWidget(self.field)

        self.btn = QPushButton()
        self.btn.setText('Wyślij')

        input_window.addLayout(input_field)
        input_window.addWidget(self.btn)

        self.status_label = QLabel()
        self.status_label.setText('status')


        main_layout.addWidget(naglowek)
        main_layout.addWidget(self.okno_czatu)
        main_layout.addLayout(input_window)
        main_layout.addWidget(self.status_label)

        self.setLayout(main_layout)

    def connect_signals(self):
        self.btn.clicked.connect(self.send_message)
        self.field.sendRequest.connect(self.btn.animateClick)
        self.filedialogbtn.clicked.connect(self.addFile)
        self.resetfilebtn.clicked.connect(self.zeroFile)

    def add_message(self, text, sender, orginal_time=False, is_info=False):
        match sender:
            case 'user':
                self.status_label.setText('Wysyłanie wiadomości')
            case 'model':
                self.status_label.setText('Generowanie odpowiedzi')
            case 'system':
                self.status_label.setText('Otrzymywanie informacji systemowej')
        viewport_with = self.okno_czatu.viewport().width()
        max_width = viewport_with / 10 * 8
        wiadomosc = QTextEdit()
        wiadomosc.setReadOnly(True)
        wiadomosc.setPlainText(text)
        wiadomosc.document().setDocumentMargin(0)
        if sender == 'system':
            wiadomosc.setStyleSheet('''
                    background-color: #101010;
                    padding: 10px;
                    border-radius: 8px;
                ''')
        else:
            wiadomosc.setStyleSheet('''
                background-color: #404040;
                padding: 10px;
                border-radius: 8px;
            ''')
        wiadomosc.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        wiadomosc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        wiadomosc.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        needed_width = wiadomosc.fontMetrics().horizontalAdvance(text) + 20
        smaller_width = min(needed_width, max_width)
        wiadomosc.setFixedWidth(int(smaller_width))
        wiadomosc.document().setTextWidth(smaller_width - 20)
        height = wiadomosc.document().size().height() + 20
        wiadomosc.setFixedHeight(int(height))
        message_box = QWidget()
        message_box.setObjectName('message_box')
        message_box.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        message_box.setStyleSheet('''
            #message_box {
                background-color: transparent;
                border-radius: 8px;
            }
            #message_box:hover {
                background-color: #303030;
            }
        ''')
        message_box.setMaximumWidth(viewport_with)
        message_box.setMaximumHeight(wiadomosc.height() + 10)
        if not is_info:
            if orginal_time == False:
                message_box.setToolTip(f'Wysłano: {datetime.now().strftime("%H:%M")}')
            else:
                message_box.setToolTip(f'Wysłano: {orginal_time}')
        message_layout = QHBoxLayout(message_box)
        message_layout.setContentsMargins(0, 0, 0, 0)
        if sender == 'user':
            message_layout.addStretch()
            message_layout.addWidget(wiadomosc)
            message_layout.addSpacing(5)
        else:
            message_layout.addSpacing(5)
            message_layout.addWidget(wiadomosc)
            message_layout.addStretch()
        self.czat_layout.insertWidget(self.czat_layout.count() - 1, message_box)
        if sender == 'user':
            self.status_label.setText('Wysłano wiadomość')
        else:
            self.status_label.setText('Odpowiedź otrzymana')

    def addFile(self):
        self.status_label.setText('Wybór pliku')
        filedialog, _ = QFileDialog.getOpenFileNames(
            self,
            'Wybierz plik',
            self.desktop_path,
            ''
        )

        if filedialog:
            self.files.extend(Path(file) for file in filedialog)
            self.status_label.setText('Wybrano pliki')
        else:
            self.status_label.setText('Anulowano wybieranie pliku')

    def zeroFile(self):
        self.files = []
        print('Wyzerowano wybrane pliki')
    # Trzeba funkcję pojawiającą kilkusekundowe okienko informacyjne na wiadomości systemowe