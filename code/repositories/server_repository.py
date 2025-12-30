"""Repositorio para operaciones básicas con servidor de archivos SMB/CIFS.

Este módulo proporciona acceso de bajo nivel a un servidor de archivos de red
mediante el protocolo SMB.
"""

import re

from config.app_config import AppConfig
from smbclient import mkdir, open_file, register_session, scandir
from smbprotocol.exceptions import SMBException

app_config = AppConfig()


class ServerRepository:
    """Repositorio para operaciones básicas con servidor de archivos SMB/CIFS.

    Proporciona operaciones primitivas sobre archivos en un servidor SMB:
    - Leer archivos
    - Escribir archivos
    - Crear directorios

    Ejemplo de uso:
        repo = ServerRepository()
        content = repo.read_file("//servidor/share/archivo.xlsx")
        repo.write_file("//servidor/share/nuevo.xlsx", content)
    """

    def __init__(self):
        """Inicializa el repositorio y establece la conexión SMB.

        Raises:
            ValueError: Si la ruta del servidor no es válida.
            ConnectionError: Si no se puede conectar al servidor SMB.
        """
        self.server_path = app_config.SERVER_PATH
        self.username = app_config.SERVER_USERNAME
        self.password = app_config.SERVER_PASSWORD

        self.server_name, self.share_name = self._parse_smb_path(self.server_path)
        self._setup_smb_connection()

        app_config.get_logs_manager().log_info(
            f"✅ Conexión SMB: //{self.server_name}/{self.share_name}"
        )

    def _parse_smb_path(self, path: str) -> tuple[str, str]:
        """Extrae servidor y share de una ruta SMB.

        Args:
            path: Ruta SMB (//servidor/share o \\\\servidor\\share)

        Returns:
            tuple[str, str]: (nombre_servidor, nombre_share)

        Raises:
            ValueError: Si la ruta no tiene formato SMB válido.
        """
        normalized = path.replace("\\", "/")
        match = re.match(r"^//([^/]+)/([^/]+)", normalized)

        if not match:
            raise ValueError(
                f"Ruta SMB inválida: {path}\nFormato esperado: //servidor/share"
            )

        return match.group(1), match.group(2)

    def _setup_smb_connection(self) -> None:
        """Registra la sesión SMB con las credenciales configuradas.

        Raises:
            ConnectionError: Si no se puede establecer la conexión.
        """
        try:
            if self.username and self.password:
                register_session(
                    self.server_name,
                    username=self.username,
                    password=self.password,
                )
                app_config.get_logs_manager().log_info(
                    f"🔐 Autenticado como: {self.username}"
                )
            else:
                app_config.get_logs_manager().log_warning(
                    "⚠️ Sin credenciales - usando autenticación predeterminada"
                )

            # Verificar conexión
            test_path = f"//{self.server_name}/{self.share_name}"
            list(scandir(test_path))

        except SMBException as e:
            raise ConnectionError(f"Error de autenticación SMB: {e}")
        except Exception as e:
            raise ConnectionError(f"No se puede conectar al servidor SMB: {e}")

    def read_file(self, file_path: str) -> bytes:
        """Lee un archivo del servidor SMB.

        Args:
            file_path: Ruta completa del archivo (//servidor/share/ruta/archivo.ext)

        Returns:
            bytes: Contenido del archivo.

        Raises:
            FileNotFoundError: Si el archivo no existe.
            IOError: Si ocurre un error al leer.
        """
        file_path = file_path.replace("\\", "/")

        try:
            with open_file(file_path, mode="rb") as f:
                return f.read()
        except FileNotFoundError:
            raise FileNotFoundError(f"Archivo no encontrado: {file_path}")
        except Exception as e:
            raise IOError(f"Error al leer {file_path}: {e}")

    def write_file(self, file_path: str, content: bytes) -> None:
        """Escribe contenido en un archivo del servidor SMB.

        Args:
            file_path: Ruta completa donde escribir (//servidor/share/ruta/archivo.ext)
            content: Contenido en bytes.

        Raises:
            IOError: Si ocurre un error al escribir.
        """
        file_path = file_path.replace("\\", "/")

        try:
            with open_file(file_path, mode="wb") as f:
                f.write(content)
        except Exception as e:
            raise IOError(f"Error al escribir {file_path}: {e}")

    def create_directory(self, dir_path: str) -> None:
        """Crea un directorio en el servidor SMB (recursivamente si es necesario).

        Args:
            dir_path: Ruta del directorio (//servidor/share/ruta/carpeta)

        Raises:
            IOError: Si ocurre un error al crear el directorio.
        """
        dir_path = dir_path.replace("\\", "/")

        try:
            parts = [p for p in dir_path.split("/") if p]

            if len(parts) < 2:
                return  # Ya estamos en el nivel del share

            current_path = f"//{parts[0]}/{parts[1]}"

            # Crear cada nivel de la jerarquía
            for part in parts[2:]:
                current_path = f"{current_path}/{part}"
                try:
                    mkdir(current_path)
                except Exception:
                    # Directorio ya existe, continuar
                    pass

        except Exception as e:
            raise IOError(f"Error al crear directorio {dir_path}: {e}")
