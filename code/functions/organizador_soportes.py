from datetime import datetime

import azure.functions as func
from config.logs_manager import LogsManager
from controller.organizador_soportes_controller import OrganizadorSoportesController

logs_manager = LogsManager()
bp_organizador_soportes = func.Blueprint()


@bp_organizador_soportes.function_name(name="OrganizadorSoportes")
@bp_organizador_soportes.timer_trigger(
    schedule="0 0 12 * * 1-5",  # Lunes a Viernes a las 7:00 AM Colombia (12:00 PM UTC)
    arg_name="myTimer",
    run_on_startup=False,
    use_monitor=True,
)
def main(myTimer: func.TimerRequest) -> None:
    """Azure Function Timer Trigger para ejecutar el proceso de organización de soportes.

    Esta función se ejecuta automáticamente de Lunes a Viernes a las 7:00 AM hora de Colombia (UTC-5).
    Invoca el controlador para ejecutar todo el proceso de organización de soportes de pago.

    Args:
        myTimer (func.TimerRequest): Objeto timer con información de la ejecución programada.

    Schedule:
        Cron expression: "0 0 12 * * 1-5" (12:00 PM UTC = 7:00 AM Colombia, Lunes a Viernes)

    Formato Cron (6 campos):
        - Segundo: 0
        - Minuto: 0
        - Hora: 12 (UTC)
        - Día del mes: * (todos)
        - Mes: * (todos)
        - Día de la semana: 1-5 (Lunes a Viernes)

    Logs:
        - Registra inicio y fin de ejecución
        - Registra resultados del proceso
        - Registra errores si ocurren
    """
    utc_timestamp = datetime.utcnow().isoformat()

    logs_manager.log_info("=" * 70)
    logs_manager.log_info("=== Azure Function: Organizador Soportes - INICIADA ===")
    logs_manager.log_info(f"=== Timestamp UTC: {utc_timestamp} ===")

    if myTimer.past_due:
        logs_manager.log_warning(" La ejecución del timer está retrasada")

    logs_manager.log_info("=" * 70)

    try:
        # Inicializar controlador
        logs_manager.log_info("Inicializando OrganizadorSoportesController...")
        controller = OrganizadorSoportesController()

        # Ejecutar proceso
        logs_manager.log_info("Ejecutando proceso de organización...")
        resultado = controller.ejecutar_organizacion()

        # Log de resultados
        logs_manager.log_info("=" * 70)
        logs_manager.log_info("=== RESUMEN DE EJECUCIÓN ===")
        logs_manager.log_info(f"Éxito: {resultado['exito']}")
        logs_manager.log_info(
            f"Registros procesados: {resultado['registros_procesados']}"
        )
        logs_manager.log_info(f"Archivos copiados: {resultado['archivos_copiados']}")
        logs_manager.log_info(f"Errores: {resultado['errores']}")
        logs_manager.log_info(f"Mensaje: {resultado['mensaje']}")
        logs_manager.log_info("=" * 70)

        if resultado["exito"]:
            logs_manager.log_info(
                "Azure Function: Organizador Soportes - FINALIZADA EXITOSAMENTE"
            )
        else:
            logs_manager.log_error(
                "Azure Function: Organizador Soportes - FINALIZADA CON ERRORES"
            )

    except Exception as e:
        error_message = f"Error crítico en Azure Function: {str(e)}"
        logs_manager.log_error("=" * 70)
        logs_manager.log_error(error_message)
        logs_manager.log_error("=" * 70)

        # Re-lanzar la excepción para que Azure Functions la registre
        raise

    finally:
        logs_manager.log_info(
            f"=== Finalizado a las: {datetime.utcnow().isoformat()} UTC ==="
        )
        logs_manager.log_info("=" * 70)
