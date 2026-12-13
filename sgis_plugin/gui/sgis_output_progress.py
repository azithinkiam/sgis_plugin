"""Shared busy indicator for synchronous print outputs."""

from functools import wraps
from threading import Event

from qgis.PyQt.QtCore import QEventLoop, Qt
from qgis.PyQt.QtWidgets import QApplication, QDialog, QLabel, QProgressBar, QPushButton, QVBoxLayout


_active_progress = None


class OutputCancelled(Exception):
    pass


class _OutputProgress(QDialog):
    def __init__(self, parent, cancellable=False):
        super().__init__(parent)
        self.cancellable = cancellable
        self.cancel_event = Event()
        self.setWindowTitle('sGIS Output')
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.CustomizeWindowHint
                            | Qt.WindowType.WindowTitleHint)
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)
        self.stage = QLabel(self)
        self.stage.setTextFormat(Qt.TextFormat.PlainText)
        self.stage.setWordWrap(True)
        if cancellable:
            self.stage.setMinimumHeight(self.stage.fontMetrics().lineSpacing() * 4)
        layout.addWidget(self.stage)
        self.bar = QProgressBar(self)
        self.bar.setRange(0, 0)
        if cancellable:
            self.bar.setMinimumHeight(32)
        layout.addWidget(self.bar)
        self.cancel_button = QPushButton('Cancel', self)
        self.cancel_button.setVisible(cancellable)
        self.cancel_button.clicked.connect(self.reject)
        layout.addWidget(self.cancel_button, alignment=Qt.AlignmentFlag.AlignHCenter)

    def reject(self):
        if self.cancellable:
            self.cancel_event.set()
            self.cancel_button.setEnabled(False)
            self.stage.setText('Cancelling... waiting for the current operation to stop.')


def output_cancel_event():
    return _active_progress.cancel_event if _active_progress is not None else None


def set_output_stage(stage, percentage=None):
    if _active_progress is not None:
        if not _active_progress.cancel_event.is_set():
            _active_progress.stage.setText(stage)
            if percentage is None:
                _active_progress.bar.setRange(0, 0)
            else:
                _active_progress.bar.setRange(0, 100)
                _active_progress.bar.setValue(percentage)
        flags = (QEventLoop.ProcessEventsFlag.AllEvents if _active_progress.cancellable
                 else QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        QApplication.processEvents(flags)


def output_progress(title, cancellable=False):
    def decorate(method):
        @wraps(method)
        def wrapped(self):
            global _active_progress
            owner = _active_progress is None
            if owner:
                parent = QApplication.activeModalWidget() or self.iface.mainWindow()
                _active_progress = _OutputProgress(parent, cancellable=cancellable)
            dialog = _active_progress
            previous_stage = dialog.stage.text()
            try:
                dialog.stage.setText(title)
                if owner:
                    dialog.show()
                set_output_stage(title)
                return method(self)
            finally:
                if owner:
                    _active_progress = None
                    dialog.hide()
                    dialog.deleteLater()
                else:
                    set_output_stage(previous_stage)
        return wrapped
    return decorate
