from qgis.core import QgsApplication
from qgis.PyQt.QtWidgets import QAction

from .provider import RPPTProcessingProvider
from .ui.dependency_dialog import DependencyInstallDialog


class RPPTPlugin:
    """Main plugin entry point: registers the Processing provider (the
    RunRPPTDiagnostic algorithm) and a single menu action for dependency
    setup. No other custom UI -- see qgis_plugin/rppt_diagnostics/README /
    core/VENDORED_FROM.md for the architecture rationale."""

    def __init__(self, iface):
        self.iface = iface
        self.provider = RPPTProcessingProvider()
        self._action = None

    def initGui(self):
        QgsApplication.processingRegistry().addProvider(self.provider)
        self._action = QAction("RPPT: Check/Install Dependencies...", self.iface.mainWindow())
        self._action.triggered.connect(self._open_dependency_dialog)
        self.iface.addPluginToMenu("&RPPT Leakage Diagnostics", self._action)

    def unload(self):
        QgsApplication.processingRegistry().removeProvider(self.provider)
        if self._action is not None:
            self.iface.removePluginMenu("&RPPT Leakage Diagnostics", self._action)
            self._action = None

    def _open_dependency_dialog(self):
        dlg = DependencyInstallDialog(self.iface.mainWindow())
        dlg.exec_()
