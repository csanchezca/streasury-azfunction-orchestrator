"""
Script para inicializar y ejecutar el Organizador de Soportes en modo desarrollo.
Crea la estructura de carpetas y archivos necesarios para pruebas y ejecuta el proceso completo.
"""

import os
import sys
from datetime import datetime

import pandas as pd
from config.app_config import config
from config.logs_manager import LogsManager
from controller.organizador_soportes_controller import OrganizadorSoportesController


def init_dev_environment():
    """Inicializa el entorno de desarrollo local."""

    if not config.IS_DEVELOPMENT:
        print(
            "⚠️  Este script solo debe ejecutarse en modo desarrollo (IS_DEVELOPMENT=true)"
        )
        return False

    print("=" * 70)
    print("INICIALIZANDO ENTORNO DE DESARROLLO LOCAL")
    print("=" * 70)

    base_path = config.SERVER_PATH
    print(f"\n📁 Ruta base: {base_path}")

    try:
        # 1. Crear estructura de carpetas de ejemplo
        print("\n1. Creando estructura de carpetas de ejemplo...")

        carpetas_ejemplo = [
            "2025/01 - Enero/01",
            "2025/01 - Enero/02",
            "2025/02 - Febrero/01",
        ]

        for carpeta in carpetas_ejemplo:
            ruta_completa = os.path.join(base_path, carpeta)
            os.makedirs(ruta_completa, exist_ok=True)
            print(f"   ✓ {ruta_completa}")

        # 2. Crear archivos históricos vacíos
        print("\n2. Creando archivos históricos de ejemplo...")

        # Histórico de soportes válidos
        if not os.path.exists(config.SERVER_HISTORICO_SOPORTES):
            df_historico = pd.DataFrame(
                columns=[
                    "Reference",
                    "Amount",
                    "Execution Date",
                    "Beneficiary",
                    "Estado",
                    "Ruta_Destino",
                    "Fecha_Proceso",
                ]
            )
            df_historico.to_excel(
                config.SERVER_HISTORICO_SOPORTES, sheet_name="Historico", index=False
            )
            print(f"   ✓ {config.SERVER_HISTORICO_SOPORTES}")
        else:
            print(f"   ℹ️  Ya existe: {config.SERVER_HISTORICO_SOPORTES}")

        # Histórico de soportes no válidos
        if not os.path.exists(config.SERVER_HISTORICO_NO_VALIDOS):
            df_no_validos = pd.DataFrame(
                columns=["Reference", "Motivo", "Fecha_Proceso"]
            )
            df_no_validos.to_excel(
                config.SERVER_HISTORICO_NO_VALIDOS, sheet_name="Historico", index=False
            )
            print(f"   ✓ {config.SERVER_HISTORICO_NO_VALIDOS}")
        else:
            print(f"   ℹ️  Ya existe: {config.SERVER_HISTORICO_NO_VALIDOS}")

        print("\n" + "=" * 70)
        print("✅ ENTORNO DE DESARROLLO INICIALIZADO CORRECTAMENTE")
        print("=" * 70)
        print(f"\n📂 Ubicación: {base_path}")

        return True

    except Exception as e:
        print(f"\n❌ Error al inicializar entorno: {e}")
        import traceback

        traceback.print_exc()
        return False


def ejecutar_organizador():
    """Ejecuta el proceso completo del Organizador de Soportes."""

    logs_manager = LogsManager()

    print("\n" + "=" * 70)
    print("EJECUTANDO ORGANIZADOR DE SOPORTES - MODO DESARROLLO")
    print("=" * 70)
    print(f"⏰ Inicio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📁 Ruta destino: {config.SERVER_PATH}")
    print("=" * 70)

    try:
        # Inicializar controlador
        print("\n🔄 Inicializando OrganizadorSoportesController...")
        controller = OrganizadorSoportesController()

        # Ejecutar proceso
        print("🚀 Ejecutando proceso de organización...\n")
        resultado = controller.ejecutar_organizacion()

        # Mostrar resultados
        print("\n" + "=" * 70)
        print("📊 RESUMEN DE EJECUCIÓN")
        print("=" * 70)

        if resultado["exito"]:
            print("✅ Estado: EXITOSO")
        else:
            print("❌ Estado: FALLIDO")

        print(f"📄 Registros procesados: {resultado['registros_procesados']}")
        print(f"📁 Archivos copiados: {resultado['archivos_copiados']}")
        print(f"⚠️  Errores: {resultado['errores']}")
        print(f"💬 Mensaje: {resultado['mensaje']}")
        print("=" * 70)
        print(f"⏰ Fin: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 70)

        return resultado["exito"]

    except Exception as e:
        print("\n" + "=" * 70)
        print("❌ ERROR CRÍTICO")
        print("=" * 70)
        print(f"Error: {str(e)}")
        print("\n📋 Traceback completo:")
        import traceback

        traceback.print_exc()
        print("=" * 70)

        logs_manager.log_error(f"Error crítico en main-prueba.py: {str(e)}")
        return False


def mostrar_menu():
    """Muestra el menú de opciones."""
    print("\n" + "=" * 70)
    print("ORGANIZADOR DE SOPORTES - MENÚ DE DESARROLLO")
    print("=" * 70)
    print("1. Inicializar entorno de desarrollo")
    print("2. Ejecutar organizador de soportes")
    print("3. Inicializar entorno + Ejecutar organizador (Completo)")
    print("4. Verificar configuración")
    print("5. Salir")
    print("=" * 70)


def verificar_configuracion():
    """Verifica y muestra la configuración actual."""
    print("\n" + "=" * 70)
    print("🔍 VERIFICACIÓN DE CONFIGURACIÓN")
    print("=" * 70)

    print("\n📋 Modo de ejecución:")
    print(f"   IS_DEVELOPMENT: {config.IS_DEVELOPMENT}")

    print("\n📋 SharePoint:")
    print(f"   SITE_URL: {config.SITE_URL}")
    print(
        f"   CLIENT_ID: {config.CLIENT_ID[:10]}..."
        if config.CLIENT_ID
        else "   CLIENT_ID: (vacío)"
    )
    print(f"   PANEL_PAGOS: {config.SHAREPOINT_PANEL_PAGOS}")
    print(f"   CARPETA_DESCARGAS: {config.SHAREPOINT_CARPETA_DESCARGAS}")

    print("\n📋 Servidor/Local:")
    print(f"   SERVER_PATH: {config.SERVER_PATH}")
    print(f"   Existe: {os.path.exists(config.SERVER_PATH)}")
    print(f"   HISTORICO_SOPORTES: {config.SERVER_HISTORICO_SOPORTES}")
    print(
        f"   Existe: {os.path.exists(config.SERVER_HISTORICO_SOPORTES) if config.SERVER_HISTORICO_SOPORTES else False}"
    )

    print("\n📋 Azure Functions:")
    print(f"   En Azure Functions: {config.is_azure_functions}")

    print("=" * 70)


def main():
    """Función principal con menú interactivo."""

    print("\n")
    print("🏢 STREASURY - ORGANIZADOR DE SOPORTES")
    print("📦 Versión: 1.0.0")
    print("🔧 Modo: DESARROLLO LOCAL")
    print("\n")

    # Verificar modo desarrollo
    if not config.IS_DEVELOPMENT:
        print("❌ ERROR: Este script solo funciona en modo desarrollo")
        print("   Configura IS_DEVELOPMENT=true en tu archivo .env")
        sys.exit(1)

    # Menú interactivo
    while True:
        mostrar_menu()

        try:
            opcion = input("\n👉 Selecciona una opción (1-5): ").strip()

            if opcion == "1":
                # Inicializar entorno
                if init_dev_environment():
                    print("\n✅ Entorno inicializado correctamente")
                else:
                    print("\n❌ Error al inicializar entorno")

            elif opcion == "2":
                # Ejecutar organizador
                if ejecutar_organizador():
                    print("\n✅ Proceso ejecutado exitosamente")
                else:
                    print("\n❌ El proceso falló, revisa los logs")

            elif opcion == "3":
                # Completo: Inicializar + Ejecutar
                print("\n🔄 Ejecutando proceso completo...\n")

                if init_dev_environment():
                    print("\n⏳ Esperando 2 segundos antes de ejecutar...\n")
                    import time

                    time.sleep(2)

                    if ejecutar_organizador():
                        print("\n✅ Proceso completo ejecutado exitosamente")
                    else:
                        print("\n❌ El organizador falló, revisa los logs")
                else:
                    print(
                        "\n❌ Error al inicializar entorno, no se ejecutará el organizador"
                    )

            elif opcion == "4":
                # Verificar configuración
                verificar_configuracion()

            elif opcion == "5":
                # Salir
                print("\n👋 ¡Hasta luego!\n")
                break

            else:
                print("\n⚠️  Opción inválida. Por favor selecciona 1-5.")

        except KeyboardInterrupt:
            print("\n\n👋 Proceso interrumpido por el usuario. ¡Hasta luego!\n")
            break
        except Exception as e:
            print(f"\n❌ Error inesperado: {e}")
            import traceback

            traceback.print_exc()


if __name__ == "__main__":
    main()
