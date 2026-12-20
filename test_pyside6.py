import sys
from PySide6.QtCore import QStandardPaths, Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QTextEdit,
    QFileDialog,
    QScrollArea
)
from PySide6.QtGui import QTextOption
from datetime import datetime
import asyncio
from qasync import QEventLoop, asyncSlot

desktop_path = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation)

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


def add_message(text, sender):
    match sender:
        case 'user':
            status_label.setText('Wysyłanie wiadomości')
        case 'model':
            status_label.setText('Otrzymywanie odpowiedzi')
        case 'system':
            status_label.setText('Otrzymywanie informacji systemowej')
    viewport_with = okno_czatu.viewport().width()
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
    message_box.setToolTip(f'Wysłano: {datetime.now().strftime("%H:%M")}')
    message_layout = QHBoxLayout(message_box)
    message_layout.setContentsMargins(0, 0, 0, 0)
    match sender:
        case 'user':
            message_layout.addStretch()
            message_layout.addWidget(wiadomosc)
            message_layout.addSpacing(5)
        case 'model' | 'system':
            message_layout.addSpacing(5)
            message_layout.addWidget(wiadomosc)
            message_layout.addStretch()
    czat_layout.insertWidget(czat_layout.count() - 1, message_box)
    match sender:
        case 'user':
            status_label.setText('Wysłano wiadomość')
            field.clear()
        case 'model':
            status_label.setText('Odpowiedź otrzymana')
        case 'system':
            status_label.setText('Informacja systemowa otrzymana')

def addFile():
    status_label.setText('Wybór pliku')
    filedialog, _ = QFileDialog.getOpenFileNames(
        window,
        'Wybierz plik',
        desktop_path,
        ''
    )
    if len(filedialog) > 0:
        if len(filedialog) == 1:
            add_message('Wybrano plik: ' + filedialog[0], 'system')
        else:
            add_message('Wybrano pliki: ' + str(filedialog), 'system')
        status_label.setText('Wybrano plik')
    else:
        status_label.setText('Nie wybrano pliku')

async def test_async():
    status_label.setText('Rozpoczynam')
    await asyncio.sleep(3)
    status_label.setText('Gotowy!')

app = QApplication(sys.argv)

window = QWidget()
window.setWindowTitle('AI Assistant')
window.resize(700, 600)

main_layout = QVBoxLayout()

naglowek = QLabel()
naglowek.setText('AI Assistant')

okno_czatu = QScrollArea()
okno_czatu.setWidgetResizable(True)
okno_czatu.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
czat = QWidget()
czat_layout = QVBoxLayout(czat)
czat_layout.addStretch()
okno_czatu.setWidget(czat)


input_window = QVBoxLayout()
input_field = QHBoxLayout()

field = MessageInput()
field.setFixedHeight(field.fontMetrics().lineSpacing() * 6 + 20)
field.setPlaceholderText('Napisz wiadomość...')
filedialogbtn = QPushButton()
filedialogbtn.setText('Wybierz plik')

input_field.addWidget(filedialogbtn)
input_field.addWidget(field)
btn = QPushButton()
btn.setText('Wyślij')

input_window.addLayout(input_field)
input_window.addWidget(btn)

status_label = QLabel()
status_label.setText('status')

asyncbtn = QPushButton()
asyncbtn.setText('Test qasync')
asyncbtn.clicked.connect(lambda: asyncio.create_task(test_async()))


btn.clicked.connect(lambda: add_message(field.toPlainText(), 'user'))
field.sendRequest.connect(btn.animateClick)
filedialogbtn.clicked.connect(addFile)
main_layout.addWidget(naglowek)
main_layout.addWidget(okno_czatu)
main_layout.addLayout(input_window)
main_layout.addWidget(status_label)
main_layout.addWidget(asyncbtn)

window.setLayout(main_layout)

window.show()

loop = QEventLoop(app)
asyncio.set_event_loop(loop)

with loop:
    loop.run_forever()