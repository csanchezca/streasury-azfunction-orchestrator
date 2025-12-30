"""Servicio para operaciones de alto nivel sobre el servidor de archivos SMB.

Proporciona métodos de negocio que utilizan ServerRepository para operaciones
complejas con archivos Excel y manejo de datos.
"""

from io import BytesIO

import openpyxl
import pandas as pd
from repositories.server_repository import ServerRepository


class ServerService:
    """Servicio para operaciones de alto nivel sobre el servidor SMB.

    Proporciona métodos especializados para:
    - Leer archivos Excel como DataFrames
    - Escribir DataFrames a Excel
    - Agregar datos a Excel existentes preservando formato
    - Escribir archivos binarios (PDFs)
    - Crear estructura de carpetas

    Ejemplo de uso:
        service = ServerService()
        df = service.read_excel_to_dataframe(
            "//servidor/share/Historico.xlsx",
            "Sheet1"
        )
    """

    def __init__(self):
        """Inicializa el servicio con una instancia de ServerRepository."""
        self.repository = ServerRepository()

    def read_excel_to_dataframe(
        self, file_path: str, sheet_name: str, **kwargs
    ) -> pd.DataFrame:
        """Lee un archivo Excel del servidor SMB como DataFrame.

        Args:
            file_path: Ruta completa del Excel (//servidor/share/archivo.xlsx)
            sheet_name: Nombre de la hoja a leer
            **kwargs: Argumentos adicionales para pd.read_excel
                (dtype, engine, usecols, etc.)

        Returns:
            pd.DataFrame: DataFrame con los datos del Excel

        Raises:
            FileNotFoundError: Si el archivo no existe
            Exception: Si hay error al procesar el Excel

        Ejemplo:
            >>> df = service.read_excel_to_dataframe(
            ...     "//servidor/share/datos.xlsx",
            ...     "Sheet1",
            ...     dtype=str,
            ...     engine="openpyxl"
            ... )
        """
        try:
            content = self.repository.read_file(file_path)
            bio = BytesIO(content)

            # Usar openpyxl por defecto para .xlsx
            if "engine" not in kwargs:
                kwargs["engine"] = "openpyxl"

            return pd.read_excel(bio, sheet_name=sheet_name, **kwargs)
        except Exception as e:
            raise Exception(
                f"Error al leer Excel {file_path}, hoja '{sheet_name}': {e}"
            )

    def write_dataframe_to_excel(
        self, df: pd.DataFrame, file_path: str, sheet_name: str = "Sheet1", **kwargs
    ) -> None:
        """Escribe un DataFrame a un archivo Excel en el servidor SMB.

        Args:
            df: DataFrame a escribir
            file_path: Ruta destino (//servidor/share/archivo.xlsx)
            sheet_name: Nombre de la hoja (default: "Sheet1")
            **kwargs: Argumentos adicionales para df.to_excel

        Raises:
            Exception: Si hay error al escribir el Excel

        Ejemplo:
            >>> service.write_dataframe_to_excel(
            ...     df,
            ...     "//servidor/share/reporte.xlsx",
            ...     sheet_name="Datos"
            ... )
        """
        try:
            bio = BytesIO()
            df.to_excel(bio, sheet_name=sheet_name, index=False, **kwargs)
            bio.seek(0)
            self.repository.write_file(file_path, bio.getvalue())
        except Exception as e:
            raise Exception(f"Error al escribir Excel {file_path}: {e}")

    def append_dataframe_to_excel(
        self, df: pd.DataFrame, file_path: str, sheet_name: str
    ) -> None:
        """Agrega un DataFrame a la primera fila vacía de un Excel existente.

        Preserva el formato original del archivo Excel.
        Útil para agregar registros a históricos sin perder formato.

        Args:
            df: DataFrame a agregar
            file_path: Ruta del Excel existente (//servidor/share/archivo.xlsx)
            sheet_name: Nombre de la hoja donde agregar

        Raises:
            FileNotFoundError: Si el archivo no existe
            ValueError: Si no se encuentra una fila vacía
            Exception: Si hay error al procesar el Excel

        Ejemplo:
            >>> service.append_dataframe_to_excel(
            ...     df_nuevos_registros,
            ...     "//servidor/share/Historico.xlsx",
            ...     "Sheet1"
            ... )
        """
        try:
            # Leer archivo existente
            content = self.repository.read_file(file_path)
            bio = BytesIO(content)

            # Cargar con openpyxl para preservar formato
            libro = openpyxl.load_workbook(bio)
            hoja = libro[sheet_name]

            # Encontrar primera fila vacía
            fila_inicio = None
            for fila in range(2, hoja.max_row + 100):  # Buscar en un rango amplio
                if all(
                    hoja.cell(row=fila, column=col).value is None
                    for col in range(1, hoja.max_column + 1)
                ):
                    fila_inicio = fila
                    break

            if fila_inicio is None:
                raise ValueError(
                    f"No se encontró una fila vacía en {file_path}, hoja '{sheet_name}'"
                )

            # Copiar datos del DataFrame al Excel
            for i, row in enumerate(df.itertuples(index=False), start=fila_inicio):
                for j, value in enumerate(row, start=1):
                    hoja.cell(row=i, column=j, value=value)

            # Guardar y escribir de vuelta
            output = BytesIO()
            libro.save(output)
            output.seek(0)
            self.repository.write_file(file_path, output.getvalue())

        except Exception as e:
            raise Exception(
                f"Error al agregar datos a {file_path}, hoja '{sheet_name}': {e}"
            )

    def write_file(self, file_path: str, content: bytes) -> None:
        """Escribe un archivo binario en el servidor SMB.

        Crea automáticamente los directorios necesarios.
        Útil para escribir PDFs, imágenes, etc.

        Args:
            file_path: Ruta completa (//servidor/share/ruta/archivo.pdf)
            content: Contenido en bytes

        Raises:
            IOError: Si hay error al escribir

        Ejemplo:
            >>> with open("soporte.pdf", "rb") as f:
            ...     content = f.read()
            >>> service.write_file(
            ...     "//servidor/share/2025/01/15/soporte_123.pdf",
            ...     content
            ... )
        """
        # Crear carpeta padre si no existe
        dir_path = "/".join(file_path.rsplit("/", 1)[:-1])
        if dir_path:
            self.create_directory(dir_path)

        self.repository.write_file(file_path, content)

    def create_directory(self, dir_path: str) -> None:
        """Crea un directorio en el servidor SMB (recursivamente).

        Args:
            dir_path: Ruta del directorio (//servidor/share/2025/01/15)

        Raises:
            IOError: Si hay error al crear

        Ejemplo:
            >>> service.create_directory("//servidor/share/2025/Enero/15")
        """
        self.repository.create_directory(dir_path)
