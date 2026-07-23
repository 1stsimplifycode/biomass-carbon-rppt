from qgis.core import QgsProcessingProvider

from .algorithms.run_diagnostic_algorithm import RunRPPTDiagnosticAlgorithm


class RPPTProcessingProvider(QgsProcessingProvider):
    def id(self):
        return "rppt"

    def name(self):
        return "RPPT Leakage Diagnostics"

    def loadAlgorithms(self):
        self.addAlgorithm(RunRPPTDiagnosticAlgorithm())
