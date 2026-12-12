"""Shared busy indicator for synchronous print outputs."""

from functools import wraps

from qgis.PyQt.QtCore import QEventLoop, Qt
from qgis.PyQt.QtWidgets import QApplication, QDialog, QLabel, QProgressBar, QVBoxLayout


_active_progress = None


class _OutputProgress(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle('sGIS Output')
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.CustomizeWindowHint
                            | Qt.WindowType.WindowTitleHint)
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)
        self.stage = QLabel(self)
        self.stage.setWordWrap(True)
        layout.addWidget(self.stage)
        bar = QProgressBar(self)
        bar.setRange(0, 0)
        layout.addWidget(bar)

    def reject(self):
        # Synchronous exports cannot be safely interrupted with Escape.
        pass


def set_output_stage(stage):
    if _active_progress is not None:
        _active_progress.stage.setText(stage)
        QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)


def output_progress(title):
    def decorate(method):
        @wraps(method)
        def wrapped(self):
            global _active_progress
            owner = _active_progress is None
            if owner:
                parent = QApplication.activeModalWidget() or self.iface.mainWindow()
                _active_progress = _OutputProgress(parent)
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
