"""Servicio para operaciones sobre SharePoint.

Proporciona métodos de alto nivel para interactuar con archivos y carpetas en SharePoint
usando autenticación con Client ID y Client Secret.
"""

import os
from io import BytesIO

import pandas as pd
from office365.sharepoint.files.file import File
from repositories.sharepoint_repository import SharePointRepository


class SharePointService:
    """Servicio para operaciones sobre SharePoint usando credenciales (client id / secret).

    Esta clase actúa como capa de servicio que utiliza SharePointRepository para obtener
    el ClientContext y exponer operaciones comunes sobre archivos en SharePoint.

    Métodos principales:
        - read_file_to_dataframe: Lee archivos Excel/CSV como pandas DataFrame
        - download_file: Descarga archivos en memoria
        - get_file_list: Lista archivos en una carpeta
        - move_all_files: Mueve todos los archivos entre carpetas
        - delete_all_files: Elimina todos los archivos de una carpeta
    """

    def __init__(self):
        """Inicializa el servicio creando una instancia de SharePointRepository.

        Atributos:
            repository (SharePointRepository): repositorio que entrega el ClientContext
        """
        self.repository = SharePointRepository()

    def read_file_to_dataframe(
        self, file_url: str, file_type: str = None, **kwargs
    ) -> pd.DataFrame:
        """Lee un archivo desde SharePoint y lo retorna como pandas.DataFrame.

        El método infiere el tipo por la extensión si file_type no se provee.
        Soporta: 'excel' (xls/xlsx) y 'csv'.

        Args:
            file_url (str): URL relativa del archivo en SharePoint.
            file_type (str, optional): 'excel'|'csv'. Si es None se infiere por extensión.
            **kwargs: Argumentos que se pasan a pandas.read_excel o pandas.read_csv.

        Returns:
            pd.DataFrame: DataFrame con el contenido del archivo.

        Raises:
            ValueError: Si no se puede inferir el tipo o file_type no es soportado.
            Exception: Propaga errores de la API de SharePoint o de pandas.

        Ejemplo:
            >>> service = SharePointService()
            >>> df = service.read_file_to_dataframe(
            ...     "/sites/site/Docs/Panel_Pagos.xls",
            ...     sheet_name="Sheet1",
            ...     dtype=str
            ... )
        """
        ctx = self.repository.get_client_context()
        response = File.open_binary(ctx, file_url)
        bio = BytesIO(response.content)

        # Inferir tipo de archivo por extensión si no se especifica
        if file_type is None:
            _, ext = os.path.splitext(file_url)
            ext = ext.lower()
            if ext in (".xls", ".xlsx"):
                file_type = "excel"
            elif ext == ".csv":
                file_type = "csv"
            else:
                raise ValueError(
                    f"No se pudo inferir el tipo de archivo desde la extensión '{ext}'. "
                    "Especifica file_type='csv' o file_type='excel'."
                )

        # Leer según tipo de archivo
        file_type = file_type.lower()
        bio.seek(0)

        if file_type == "excel":
            return pd.read_excel(bio, **kwargs)
        elif file_type == "csv":
            return pd.read_csv(bio, **kwargs)
        else:
            raise ValueError(
                f"file_type '{file_type}' no soportado. Use 'csv' o 'excel'."
            )

    def download_file(self, file_url: str) -> BytesIO:
        """Descarga un archivo de SharePoint y devuelve su contenido en memoria.

        Args:
            file_url (str): URL relativa del archivo en SharePoint.

        Returns:
            BytesIO: Stream en memoria con el contenido del archivo.

        Raises:
            Exception: Propaga errores de la API de SharePoint.

        Ejemplo:
            >>> service = SharePointService()
            >>> content = service.download_file("/sites/site/Docs/archivo.pdf")
            >>> pdf_bytes = content.getvalue()
        """
        ctx = self.repository.get_client_context()
        response = File.open_binary(ctx, file_url)
        return BytesIO(response.content)

    def get_file_list(self, folder_url: str) -> list[str]:
        """Lista los nombres de los archivos contenidos en una carpeta de SharePoint.

        Args:
            folder_url (str): URL relativa de la carpeta en SharePoint.

        Returns:
            list[str]: Lista con los nombres de los archivos encontrados.

        Raises:
            Exception: Propaga errores de la API de SharePoint.

        Ejemplo:
            >>> service = SharePointService()
            >>> archivos = service.get_file_list("/sites/site/Docs/Descargas")
            >>> print(archivos)  # ['archivo1.pdf', 'archivo2.pdf']
        """
        ctx = self.repository.get_client_context()
        folder = ctx.web.get_folder_by_server_relative_url(folder_url)
        files = folder.files.get().execute_query()
        return [f.properties["Name"] for f in files]

    def move_all_files(
        self, folder_url_origen: str, folder_url_destino: str, overwrite: bool = True
    ) -> dict:
        """Mueve todos los archivos de una carpeta a otra en SharePoint.

        Ejecuta operaciones individuales para cada archivo.
        La API de SharePoint no soporta operaciones batch para moveto().

        Args:
            folder_url_origen (str): URL relativa de la carpeta origen.
                Ejemplo: /sites/GF-Finanzas/Shared Documents/Descargas
            folder_url_destino (str): URL relativa de la carpeta destino.
                Ejemplo: /sites/GF-Finanzas/Shared Documents/Backup
            overwrite (bool): Si True, sobrescribe archivos existentes en destino.
                Por defecto True.

        Returns:
            dict: Resultado con estadísticas de la operación:
                - "total": Número total de archivos encontrados
                - "exitosos": Número de archivos movidos exitosamente
                - "errores": Número de errores
                - "detalles_errores": Lista de errores individuales

        Raises:
            Exception: Propaga errores críticos de la API de SharePoint.

        Ejemplo:
            >>> service = SharePointService()
            >>> resultado = service.move_all_files(
            ...     "/sites/site/Docs/Descargas",
            ...     "/sites/site/Docs/Backup",
            ...     overwrite=True
            ... )
            >>> print(f"Movidos: {resultado['exitosos']}/{resultado['total']}")
        """
        ctx = self.repository.get_client_context()

        # Normalizar rutas (eliminar trailing slashes)
        folder_url_origen = folder_url_origen.rstrip("/")
        folder_url_destino = folder_url_destino.rstrip("/")

        # Obtener lista de archivos en carpeta origen
        folder_origen = ctx.web.get_folder_by_server_relative_url(folder_url_origen)
        files = folder_origen.files
        ctx.load(files)
        ctx.execute_query()

        total_archivos = len(files)
        if total_archivos == 0:
            return {
                "total": 0,
                "exitosos": 0,
                "errores": 0,
                "detalles_errores": [],
            }

        # Mover cada archivo individualmente
        flag = 1 if overwrite else 0
        exitosos = 0
        errores = []

        for file in files:
            try:
                # Cargar propiedades del archivo explícitamente
                ctx.load(file)
                ctx.execute_query()

                file_name = file.properties["Name"]

                # Obtener la URL completa del archivo origen desde sus propiedades
                file_url_origen = file.properties["ServerRelativeUrl"]

                # Construir URL destino completa: /carpeta/destino/archivo.pdf
                file_url_destino = f"{folder_url_destino}/{file_name}"

                # Obtener referencia al archivo y moverlo
                file_to_move = ctx.web.get_file_by_server_relative_url(file_url_origen)
                file_to_move.moveto(file_url_destino, flag)
                ctx.execute_query()

                exitosos += 1

            except Exception as e:
                errores.append(
                    {
                        "archivo": file.properties.get("Name", "desconocido"),
                        "error": str(e),
                    }
                )

        return {
            "total": total_archivos,
            "exitosos": exitosos,
            "errores": len(errores),
            "detalles_errores": errores,
        }

    def delete_all_files(self, folder_url: str) -> dict:
        """Elimina todos los archivos de una carpeta en SharePoint.

        No elimina la carpeta misma, solo su contenido.
        Ejecuta operaciones individuales para cada archivo.

        Args:
            folder_url (str): URL relativa de la carpeta en SharePoint.
                Ejemplo: /sites/GF-Finanzas/Shared Documents/Descargas

        Returns:
            dict: Resultado con estadísticas de la operación:
                - "total": Número total de archivos encontrados
                - "eliminados": Número de archivos eliminados exitosamente
                - "errores": Número de errores
                - "detalles_errores": Lista de errores individuales

        Raises:
            Exception: Propaga errores críticos de la API de SharePoint.

        Ejemplo:
            >>> service = SharePointService()
            >>> resultado = service.delete_all_files(
            ...     "/sites/site/Docs/Descargas"
            ... )
            >>> print(f"Eliminados: {resultado['eliminados']}/{resultado['total']}")
        """
        ctx = self.repository.get_client_context()

        # Normalizar ruta
        folder_url = folder_url.rstrip("/")

        # Obtener lista de archivos
        folder = ctx.web.get_folder_by_server_relative_url(folder_url)
        files = folder.files
        ctx.load(files)
        ctx.execute_query()

        total_archivos = len(files)
        if total_archivos == 0:
            return {
                "total": 0,
                "eliminados": 0,
                "errores": 0,
                "detalles_errores": [],
            }

        # Crear lista de archivos a eliminar (evitar modificar colección mientras iteramos)
        archivos_a_eliminar = [
            {
                "name": f.properties["Name"],
                "url": f"{folder_url}/{f.properties['Name']}",
            }
            for f in files
        ]

        # Eliminar cada archivo individualmente
        eliminados = 0
        errores = []

        for archivo_info in archivos_a_eliminar:
            try:
                file_obj = ctx.web.get_file_by_server_relative_url(archivo_info["url"])
                file_obj.delete_object()
                ctx.execute_query()
                eliminados += 1

            except Exception as e:
                errores.append(
                    {
                        "archivo": archivo_info["name"],
                        "error": str(e),
                    }
                )

        return {
            "total": total_archivos,
            "eliminados": eliminados,
            "errores": len(errores),
            "detalles_errores": errores,
        }
