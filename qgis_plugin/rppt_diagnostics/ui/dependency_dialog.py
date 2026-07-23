"""
Dependency-install dialog: the one deliberate exception to the "no custom
GUI, Processing algorithm only" architecture. pip install is slow,
permission-sensitive, and mutates the environment -- it should not run
silently inside processAlgorithm() (which may execute off the GUI thread and
in headless qgis_process contexts with no user present to prompt), so it gets
its own small dialog with a visible log and explicit user action instead.
"""

from __future__ import annotations

import sys

from qgis.PyQt.QtCore import QProcess
from qgis.PyQt.QtWidgets import QDialog, QDialogButtonBox, QLabel, QPlainTextEdit, QProgressBar, QPushButton, QVBoxLayout

from ..adapters.dependency_check import check_dependencies, missing_packages


class DependencyInstallDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("RPPT: Check/Install Dependencies")
        self.resize(560, 380)
        self._process: QProcess | None = None
        self._pending = []  # list of pip package names still to install

        layout = QVBoxLayout(self)
        self.status_label = QLabel("Checking dependencies...")
        layout.addWidget(self.status_label)

        self.log = QPlainTextEdit(self)
        self.log.setReadOnly(True)
        layout.addWidget(self.log)

        self.progress = QProgressBar(self)
        self.progress.setRange(0, 0)  # indeterminate until we know the plan
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

        self.install_button = QPushButton("Install missing packages")
        self.install_button.clicked.connect(self._start_install)
        layout.addWidget(self.install_button)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)

        self._refresh_status()

    # ------------------------------------------------------------------

    def _refresh_status(self):
        status = check_dependencies()
        lines = [f"  {'OK' if ok else 'MISSING':7s} {name}" for name, ok in status.items()]
        self.log.appendPlainText("Current status:\n" + "\n".join(lines) + "\n")
        try:
            missing = missing_packages()
        except RuntimeError as e:
            self.status_label.setText("Unexpected environment problem -- see log.")
            self.log.appendPlainText(f"ERROR: {e}")
            self.install_button.setEnabled(False)
            return
        if not missing:
            self.status_label.setText("All required packages are present. Nothing to install.")
            self.install_button.setEnabled(False)
        else:
            names = ", ".join(pkg for _, pkg in missing)
            self.status_label.setText(f"Missing: {names}")
            self._pending = [pkg for _, pkg in missing]

    # ------------------------------------------------------------------

    def _start_install(self):
        if not self._pending:
            return
        self.install_button.setEnabled(False)
        self.progress.setVisible(True)
        self._install_next()

    def _install_next(self):
        if not self._pending:
            self.progress.setVisible(False)
            self.status_label.setText("Install finished -- re-checking...")
            self._refresh_status()
            return
        pkg = self._pending.pop(0)
        self.log.appendPlainText(f"\n$ {sys.executable} -m pip install {pkg}")
        self._process = QProcess(self)
        self._process.setProcessChannelMode(QProcess.MergedChannels)
        self._process.readyReadStandardOutput.connect(self._on_output)
        self._process.finished.connect(lambda code, status: self._on_finished(pkg, code))
        self._process.start(sys.executable, ["-m", "pip", "install", pkg])

    def _on_output(self):
        if self._process is None:
            return
        data = bytes(self._process.readAllStandardOutput()).decode("utf-8", errors="replace")
        self.log.appendPlainText(data.rstrip())

    def _on_finished(self, pkg: str, exit_code: int):
        if exit_code != 0:
            self.log.appendPlainText(
                f"\nFAILED to install {pkg} (exit code {exit_code}). If this is a permission "
                f"error, try running QGIS as administrator, or install manually via an OSGeo4W "
                f"shell: python -m pip install --user {pkg}"
            )
            # Stop the chain on first failure rather than masking it with
            # further installs that may also fail for the same reason.
            self._pending = []
        self._install_next()
