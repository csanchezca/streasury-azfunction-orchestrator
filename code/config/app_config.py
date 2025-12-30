"""Configuración centralizada de la aplicación para producción.

Carga variables de entorno requeridas para conectarse a SharePoint y al servidor de archivos.
"""

import os
from typing import Optional

from pydantic_settings import BaseSettings

from .logs_manager import LogsManager


class AppConfig(BaseSettings):
    """Configuración de la aplicación - Carga desde variables de entorno.

    Variables requeridas:
        SharePoint:
            - CLIENT_ID
            - CLIENT_SECRET
            - SITE_URL
            - SHAREPOINT_PANEL_PAGOS
            - SHAREPOINT_RUTAS_DESTINO
            - SHAREPOINT_CARPETA_DESCARGAS
            - SHAREPOINT_BACKUP

        Servidor de archivos:
            - SERVER_PATH
            - SERVER_HISTORICO_SOPORTES
            - SERVER_HISTORICO_NO_VALIDOS
            - SERVER_USERNAME (opcional)
            - SERVER_PASSWORD (opcional)
    """

    # SharePoint
    CLIENT_ID: str
    CLIENT_SECRET: str
    SITE_URL: str
    SHAREPOINT_PANEL_PAGOS: str
    SHAREPOINT_RUTAS_DESTINO: str
    SHAREPOINT_CARPETA_DESCARGAS: str
    SHAREPOINT_BACKUP: str

    # Servidor de archivos
    SERVER_PATH: str
    SERVER_HISTORICO_SOPORTES: str
    SERVER_HISTORICO_NO_VALIDOS: str
    SERVER_USERNAME: Optional[str] = ""
    SERVER_PASSWORD: Optional[str] = ""

    class Config:
        env_file = ".env"
        case_sensitive = False

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._logs_manager = LogsManager()
        self._log_startup()

    def _log_startup(self) -> None:
        """Registra información básica al iniciar."""
        env = "Azure Functions" if self.is_azure_functions() else "Local"
        self._logs_manager.log_info(f"Aplicación iniciada - Entorno: {env}")
        self._logs_manager.log_info(f"SharePoint: {self.SITE_URL}")
        self._logs_manager.log_info(f"Servidor: {self.SERVER_PATH}")

    def is_azure_functions(self) -> bool:
        """Verifica si está corriendo en Azure Functions."""
        return os.getenv("FUNCTIONS_WORKER_RUNTIME") is not None

    def get_logs_manager(self) -> LogsManager:
        """Devuelve el gestor de logs."""
        return self._logs_manager


# Instancia global
config = AppConfig()
