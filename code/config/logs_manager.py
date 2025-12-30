import logging
import sys
from typing import Optional


class LogsManager:
    """
    LogsManager simplificado para Azure Functions y desarrollo local.
    Siempre loguea a stdout/stderr.
    """

    def __init__(self, logger_name: Optional[str] = None):
        self.logger_name = logger_name or "streasury-soportes"
        self._setup_logging()

    def _setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            handlers=[logging.StreamHandler(sys.stdout)],
            force=True,
        )
        self.logger = logging.getLogger(self.logger_name)
        self.logger.info("Logging inicializado (stdout)")

    def log_debug(self, message: str, details: str = ""):
        self.logger.debug(message)

    def log_info(self, message: str, details: str = ""):
        self.logger.info(message)

    def log_warning(self, message: str, details: str = ""):
        self.logger.warning(message)

    def log_error(self, message: str, details: str = ""):
        self.logger.error(message)

    def log_critical(self, message: str, details: str = ""):
        self.logger.critical(message)
