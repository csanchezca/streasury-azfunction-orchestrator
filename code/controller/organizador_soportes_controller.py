import os
import re
from typing import Dict, List

import pandas as pd
import pdfplumber
from config.app_config import AppConfig
from config.logs_manager import LogsManager
from services.server_service import ServerService
from services.sharepoint_service import SharePointService

app_config = AppConfig()
logs_manager = LogsManager()


class OrganizadorSoportesController:
    """Controlador para orquestar el proceso de organización de soportes de pago.

    Esta clase contiene toda la lógica de negocio para:
    - Extraer datos de PDFs
    - Procesar archivos Excel desde SharePoint y servidor
    - Crear estructura de carpetas por fecha
    - Copiar, renombrar y organizar archivos
    - Actualizar históricos

    Ejemplo de uso:
        controller = OrganizadorSoportesController()
        resultado = controller.ejecutar_organizacion()
    """

    MESES = {
        "01": "01 - Enero",
        "02": "02 - Febrero",
        "03": "03 - Marzo",
        "04": "04 - Abril",
        "05": "05 - Mayo",
        "06": "06 - Junio",
        "07": "07 - Julio",
        "08": "08 - Agosto",
        "09": "09 - Septiembre",
        "10": "10 - Octubre",
        "11": "11 - Noviembre",
        "12": "12 - Diciembre",
    }

    def __init__(self):
        """Inicializa el controlador con los servicios necesarios.

        Atributos:
            sharepoint_service (SharePointService): Servicio para operaciones en SharePoint.
            server_service (ServerService): Servicio para operaciones en servidor físico.
            logs_manager (LogsManager): Gestor de logs.
        """
        self.sharepoint_service = SharePointService()
        self.server_service = ServerService()
        self.logs_manager = logs_manager
        self.logs_manager.log_info("OrganizadorSoportesController inicializado")

    def extraer_datos_pdf(self, contenido_bytes: bytes) -> List[Dict[str, str]]:
        """Extrae valores clave del PDF y los devuelve en una lista de diccionarios por página.

        Args:
            contenido_bytes (bytes): Contenido del PDF en bytes (desde SharePoint).

        Returns:
            List[Dict[str, str]]: Lista de diccionarios con datos por página.
                Cada dict contiene: Reference, Amount, Execution Date, Beneficiary.

        Raises:
            Exception: Si hay error al procesar el PDF.
        """
        from io import BytesIO

        resultados = []
        try:
            with pdfplumber.open(BytesIO(contenido_bytes)) as pdf:
                for num_pagina, pagina in enumerate(pdf.pages, start=1):
                    datos = {
                        "Reference": "",
                        "Amount": "",
                        "Execution Date": "",
                        "Beneficiary": "",
                    }
                    texto = pagina.extract_text()

                    if texto:
                        lineas = texto.split("\n")
                        i = 0
                        while i < len(lineas):
                            linea = lineas[i].strip()

                            if "Reference:" in linea:
                                match = re.search(r"Reference:\s*(\d+)", linea)
                                if match:
                                    datos["Reference"] = match.group(1)

                            elif "- amount:" in linea:
                                match = re.search(
                                    r"-\s*amount:\s*([\d\s,.]+)\s*(C|U|H)", linea
                                )
                                if match:
                                    datos["Amount"] = match.group(1).strip()

                            elif "- execution date:" in linea:
                                match = re.search(r"-\s*execution date:\s*(\S+)", linea)
                                if match:
                                    datos["Execution Date"] = match.group(1)

                            elif "Beneficiary:" in linea:
                                i += 1
                                # Saltar líneas vacías
                                while i < len(lineas) and not lineas[i].strip():
                                    i += 1
                                if i < len(lineas):
                                    datos["Beneficiary"] = lineas[i].strip()

                            i += 1

                    resultados.append(datos)

            self.logs_manager.log_info(f"PDF procesado, páginas: {len(resultados)}")
            return resultados

        except Exception as e:
            self.logs_manager.log_error(f"Error al extraer datos de PDF: {e}")
            raise

    def cargar_panel_pagos(self) -> pd.DataFrame:
        """Carga el Panel de Pagos desde SharePoint.

        Returns:
            pd.DataFrame: DataFrame con el panel de pagos.

        Raises:
            Exception: Si hay error al cargar el archivo.
        """
        try:
            self.logs_manager.log_info("Cargando Panel de Pagos desde SharePoint...")
            df = self.sharepoint_service.read_file_to_dataframe(
                app_config.SHAREPOINT_PANEL_PAGOS,
                file_type="excel",
                sheet_name="Sheet0",
                engine="xlrd",  # Para archivos .xls
            )
            self.logs_manager.log_info(f"Panel de Pagos cargado: {len(df)} registros")
            return df
        except Exception as e:
            self.logs_manager.log_error(f"Error al cargar Panel de Pagos: {e}")
            raise

    def cargar_rutas_destino(self) -> pd.DataFrame:
        """Carga el archivo de configuración de rutas destino desde SharePoint.

        Returns:
            pd.DataFrame: DataFrame con las rutas de destino.

        Raises:
            Exception: Si hay error al cargar el archivo.
        """
        try:
            self.logs_manager.log_info("Cargando Rutas Destino desde SharePoint...")
            df = self.sharepoint_service.read_file_to_dataframe(
                app_config.SHAREPOINT_RUTAS_DESTINO,
                file_type="excel",
                sheet_name="Hoja1",
                engine="openpyxl",  # Para archivos .xlsx
            )
            self.logs_manager.log_info(f"Rutas Destino cargadas: {len(df)} registros")
            return df
        except Exception as e:
            self.logs_manager.log_error(f"Error al cargar Rutas Destino: {e}")
            raise

    def obtener_rutas_archivos(
        self, df: pd.DataFrame, columna_archivos: int = 0
    ) -> Dict[str, str]:
        """Busca archivos en SharePoint basados en una lista extraída del DataFrame.

        Args:
            df (pd.DataFrame): DataFrame con nombres de archivos (sin extensión).
            columna_archivos (int): Índice de la columna donde están los nombres.

        Returns:
            Dict[str, str]: Diccionario {nombre_sin_extension: nombre_completo_archivo}.
        """
        try:
            lista_archivos = df.iloc[:, columna_archivos].dropna().tolist()
            archivos_sharepoint = self.sharepoint_service.get_file_list(
                app_config.SHAREPOINT_CARPETA_DESCARGAS
            )

            archivos_encontrados = {}
            for archivo in archivos_sharepoint:
                nombre_sin_ext, _ = os.path.splitext(archivo)
                if nombre_sin_ext in lista_archivos:
                    archivos_encontrados[nombre_sin_ext] = archivo

            self.logs_manager.log_info(
                f"Archivos encontrados: {len(archivos_encontrados)}/{len(lista_archivos)}"
            )
            return archivos_encontrados

        except Exception as e:
            self.logs_manager.log_error(f"Error al buscar archivos: {e}")
            return {}

    def extraer_datos_excel(self, df: pd.DataFrame, referencia: str) -> Dict[str, str]:
        """Busca una referencia en el DataFrame y devuelve el valor de 'Ordenante de pagos/Emisor'.

        Args:
            df (pd.DataFrame): DataFrame del Panel de Pagos.
            referencia (str): Referencia a buscar.

        Returns:
            Dict[str, str]: Diccionario con 'Compañia' o mensaje de error.
        """
        try:
            columnas_necesarias = {"Referencia", "Ordenante de pagos/Emisor"}
            if not columnas_necesarias.issubset(df.columns):
                return {
                    "error": f"Columnas necesarias {columnas_necesarias} no encontradas"
                }

            fila = df[df["Referencia"] == referencia]
            if not fila.empty:
                return {"Compañia": fila["Ordenante de pagos/Emisor"].values[0]}
            else:
                return {"error": "Referencia no encontrada"}

        except Exception as e:
            self.logs_manager.log_error(f"Error al extraer datos de Excel: {e}")
            return {"error": str(e)}

    def extraer_datos_rutas(self, tabla_rutas: pd.DataFrame, nombre: str) -> str:
        """Extrae la ruta de destino desde la tabla de rutas.

        Args:
            tabla_rutas (pd.DataFrame): DataFrame con rutas configuradas.
            nombre (str): Nombre de la compañía a buscar.

        Returns:
            str: Ruta destino o None si no se encuentra.
        """
        fila = tabla_rutas[tabla_rutas.iloc[:, 0] == nombre]
        if not fila.empty:
            return fila.iloc[0, 3]  # Columna 4 (índice 3)
        return None

    def filtrar_por_estado(self, df: pd.DataFrame) -> pd.DataFrame:
        """Filtra el DataFrame excluyendo registros donde Estado sea 'c'.

        Args:
            df (pd.DataFrame): DataFrame a filtrar.

        Returns:
            pd.DataFrame: DataFrame filtrado con columnas específicas.
        """
        columnas_requeridas = [
            "Referencia",
            "Estado",
            "Ordenante de pagos/Emisor",
            "Fecha de ejecución",
            "Importe",
            "Usuario",
            "Third party/Counterparty",
        ]

        if "Estado" not in df.columns:
            raise ValueError("El DataFrame no contiene columna 'Estado'")

        df_filtrado = df[df["Estado"] != "c"]
        columnas_existentes = [
            col for col in columnas_requeridas if col in df_filtrado.columns
        ]

        self.logs_manager.log_info(f"Registros no confirmados: {len(df_filtrado)}")
        return df_filtrado[columnas_existentes]

    def verificar_o_crear_carpetas(
        self, ruta_base: str, año: str, mes: str, dia: str
    ) -> str:
        """Verifica y crea las carpetas de año, mes y día si no existen.

        Args:
            ruta_base (str): Ruta base donde crear la estructura.
            año (str): Año (formato YYYY).
            mes (str): Mes (formato MM).
            dia (str): Día (formato DD).

        Returns:
            str: Ruta completa de la carpeta creada.
        """
        if not ruta_base or not isinstance(ruta_base, str) or ruta_base.strip() == "":
            self.logs_manager.log_warning(f"Ruta inválida: {ruta_base}")
            return ""

        try:
            mes_nombre = self.MESES.get(mes, mes)
            ruta_completa = os.path.join(ruta_base, año, mes_nombre, dia)
            self.server_service.repository.create_directory(ruta_completa)
            return ruta_completa

        except Exception as e:
            self.logs_manager.log_error(f"Error al crear carpetas: {e}")
            return ""

    def extraer_fechas_y_crear_carpetas(self, df: pd.DataFrame) -> str:
        """Procesa un DataFrame para extraer fechas y organizar archivos en carpetas.

        Args:
            df (pd.DataFrame): DataFrame con columnas 'Fecha de pago' y 'Ruta destino'.

        Returns:
            str: Mensaje de finalización del proceso.
        """
        columnas_requeridas = ["Fecha de pago", "Ruta destino"]
        if not all(col in df.columns for col in columnas_requeridas):
            mensaje = "Columnas requeridas no encontradas en DataFrame"
            self.logs_manager.log_error(mensaje)
            return f"{mensaje}"

        df = df.dropna(subset=["Fecha de pago"])
        df["Ruta destino"] = df["Ruta destino"].astype(str).str.strip()
        df["Ruta destino"] = df["Ruta destino"].replace(
            ["nan", "None", "", "NaN"], None
        )

        df["Fecha de pago"] = pd.to_datetime(
            df["Fecha de pago"], format="%d/%m/%Y", errors="coerce"
        )
        df = df.dropna(subset=["Fecha de pago"])

        for _, row in df.iterrows():
            fecha = row["Fecha de pago"]
            año = str(fecha.year)
            mes_numero = str(fecha.month).zfill(2)
            mes_nombre = self.MESES.get(mes_numero, mes_numero)
            dia = str(fecha.day).zfill(2)
            ruta_base = row["Ruta destino"]

            if ruta_base and isinstance(ruta_base, str):
                self.verificar_o_crear_carpetas(ruta_base, año, mes_nombre, dia)

        return "Carpetas creadas correctamente"

    def copiar_y_renombrar_archivos(self, df: pd.DataFrame) -> pd.DataFrame:
        """Copia y renombra archivos usando información del DataFrame.

        Args:
            df (pd.DataFrame): DataFrame con columnas necesarias para copiar archivos.

        Returns:
            pd.DataFrame: DataFrame actualizado con columna 'Copiado'.
        """
        columnas_requeridas = [
            "Referencia SAP",
            "Fecha de pago",
            "Valor",
            "Referencia Streasury",
            "Ruta origen",
            "Ruta destino",
            "Copiado",
            "Propuesta",
        ]

        if not all(col in df.columns for col in columnas_requeridas):
            raise ValueError("Faltan columnas en el DataFrame")

        df["Copiado"] = df.get("Copiado", "")
        df["Fecha de pago"] = pd.to_datetime(
            df["Fecha de pago"], format="%d/%m/%Y", errors="coerce"
        )
        df = df.dropna(subset=["Fecha de pago"])

        for index, row in df.iterrows():
            if str(row["Copiado"]).strip().upper() == "OK":
                continue

            fecha = row["Fecha de pago"]
            año = str(fecha.year)
            mes_numero = str(fecha.month).zfill(2)
            mes_nombre = self.MESES.get(mes_numero, mes_numero)
            dia = str(fecha.day).zfill(2)

            ruta_base = row["Ruta destino"]
            ruta_origen_sharepoint = row["Ruta origen"]

            if pd.isnull(ruta_base) or str(ruta_base).strip() == "":
                self.logs_manager.log_error(f"Ruta destino nula en fila {index}")
                df.at[index, "Copiado"] = "Error"
                continue

            if (
                pd.isnull(ruta_origen_sharepoint)
                or str(ruta_origen_sharepoint).strip() == ""
            ):
                self.logs_manager.log_error(f"Ruta origen nula en fila {index}")
                df.at[index, "Copiado"] = "Error"
                continue

            ruta_base = str(ruta_base).strip()
            referencia_sap = str(row["Referencia SAP"]).strip()
            referencia_treasury = str(row["Referencia Streasury"]).strip()
            valor = str(row["Valor"]).replace(",", "").strip()

            nuevo_nombre = f"{referencia_sap}_{fecha.strftime('%Y-%m-%d')}_{valor}_{referencia_treasury}.pdf"
            ruta_destino = os.path.join(ruta_base, año, mes_nombre, dia, nuevo_nombre)

            try:
                # Descargar de SharePoint
                contenido = self.sharepoint_service.download_file(
                    ruta_origen_sharepoint
                )

                # Guardar en servidor
                self.server_service.repository.write_file(
                    ruta_destino, contenido.getvalue()
                )

                df.at[index, "Copiado"] = "OK"
                self.logs_manager.log_info(f"Archivo copiado: {nuevo_nombre}")

            except Exception as e:
                self.logs_manager.log_error(f"Error al copiar archivo: {e}")
                df.at[index, "Copiado"] = "Error"

        return df

    def ejecutar_organizacion(self) -> Dict[str, any]:
        """Ejecuta el proceso completo de organización de soportes.

        Este método replica la lógica del script original:
        1. Cargar Panel de Pagos y Rutas Destino desde SharePoint
        2. Obtener lista de archivos PDF en SharePoint
        3. Procesar cada PDF: extraer datos + buscar en Panel + buscar ruta
        4. Crear DataFrame consolidado
        5. Crear estructura de carpetas
        6. Copiar y renombrar archivos
        7. Actualizar históricos
        8. Limpiar carpetas

        Returns:
            Dict[str, any]: Diccionario con resultados del proceso.
        """
        self.logs_manager.log_info("=" * 70)
        self.logs_manager.log_info("INICIANDO PROCESO DE ORGANIZACIÓN DE SOPORTES")
        self.logs_manager.log_info("=" * 70)

        resultado = {
            "exito": False,
            "registros_procesados": 0,
            "archivos_copiados": 0,
            "errores": 0,
            "mensaje": "",
        }

        try:
            # 1. Cargar datos desde SharePoint
            tabla_base = self.cargar_panel_pagos()
            tabla_rutas = self.cargar_rutas_destino()
            archivos_encontrados = self.obtener_rutas_archivos(tabla_base)

            # 2. Procesar cada archivo PDF
            lista_datos = []
            for nombre, archivo_completo in archivos_encontrados.items():
                self.logs_manager.log_info(f"Procesando archivo: {nombre}")

                # Descargar PDF de SharePoint
                archivo_url = (
                    f"{app_config.SHAREPOINT_CARPETA_DESCARGAS}/{archivo_completo}"
                )
                contenido_pdf = self.sharepoint_service.download_file(archivo_url)

                # Extraer datos del PDF
                lista_datos_extraidos = self.extraer_datos_pdf(contenido_pdf.getvalue())

                # Buscar datos en Panel de Pagos
                datos_excel = self.extraer_datos_excel(tabla_base, nombre)
                negocio = datos_excel.get("Compañia", None)

                # Buscar ruta destino
                ruta_destino = (
                    self.extraer_datos_rutas(tabla_rutas, negocio) if negocio else None
                )

                # Crear registros consolidados
                for datos_extraidos in lista_datos_extraidos:
                    fila = {
                        "Referencia Streasury": nombre,
                        "Referencia SAP": datos_extraidos.get("Reference", None),
                        "Valor": datos_extraidos.get("Amount", None),
                        "Fecha de pago": datos_extraidos.get("Execution Date", None),
                        "Beneficiario": datos_extraidos.get("Beneficiary", None),
                        "Compañia": negocio,
                        "Propuesta": "Por definir",
                        "Ruta origen": archivo_url,
                        "Ruta destino": ruta_destino,
                        "Copiado": "",
                    }
                    lista_datos.append(fila)

            # 3. Crear DataFrame consolidado
            df = pd.DataFrame(lista_datos)
            resultado["registros_procesados"] = len(df)

            if df.empty:
                resultado["mensaje"] = "No hay registros para procesar"
                self.logs_manager.log_warning(resultado["mensaje"])
                return resultado

            # 4. Crear estructura de carpetas
            self.extraer_fechas_y_crear_carpetas(df)

            # 5. Copiar y renombrar archivos
            df = self.copiar_y_renombrar_archivos(df)
            resultado["archivos_copiados"] = len(df[df["Copiado"] == "OK"])
            resultado["errores"] = len(df[df["Copiado"] == "Error"])

            # 6. Actualizar histórico de soportes válidos
            self.logs_manager.log_info("Actualizando histórico de soportes...")
            self.server_service.append_dataframe_to_excel(
                df, app_config.SERVER_HISTORICO_SOPORTES, sheet_name="Sheet1"
            )

            # 7. Actualizar histórico de soportes no válidos
            df_no_validos = self.filtrar_por_estado(tabla_base)
            self.server_service.append_dataframe_to_excel(
                df_no_validos,
                app_config.SERVER_HISTORICO_NO_VALIDOS,
                sheet_name="Sheet1",
            )

            # 8. Limpiar carpetas
            self.logs_manager.log_info("Limpiando carpetas...")

            self.logs_manager.log_info(
                f"Moviendo archivos de '{app_config.SHAREPOINT_CARPETA_DESCARGAS}' "
                f"a '{app_config.SHAREPOINT_BACKUP}'..."
            )
            archivos_movidos = self.sharepoint_service.move_all_files(
                app_config.SHAREPOINT_CARPETA_DESCARGAS, app_config.SHAREPOINT_BACKUP
            )
            self.logs_manager.log_info(
                f"{archivos_movidos} archivos movidos a backup en SharePoint"
            )

            # 8.2 Limpiar carpeta de descargas (eliminar archivos restantes en SharePoint)
            self.logs_manager.log_info(
                f"Limpiando carpeta '{app_config.SHAREPOINT_CARPETA_DESCARGAS}'..."
            )
            archivos_eliminados = self.sharepoint_service.delete_all_files(
                app_config.SHAREPOINT_CARPETA_DESCARGAS
            )
            self.logs_manager.log_info(
                f"{archivos_eliminados} archivos eliminados de SharePoint"
            )

            # Resultado final
            resultado["exito"] = True
            resultado["mensaje"] = "Proceso completado exitosamente"

            self.logs_manager.log_info("=" * 70)
            self.logs_manager.log_info("PROCESO FINALIZADO EXITOSAMENTE")
            self.logs_manager.log_info(
                f"Registros procesados: {resultado['registros_procesados']}"
            )
            self.logs_manager.log_info(
                f"Archivos copiados: {resultado['archivos_copiados']}"
            )
            self.logs_manager.log_info(f"Errores: {resultado['errores']}")
            self.logs_manager.log_info("=" * 70)

            return resultado

        except Exception as e:
            resultado["mensaje"] = f"Error en el proceso: {str(e)}"
            self.logs_manager.log_error(resultado["mensaje"])
            self.logs_manager.log_error("=" * 70)
            raise
