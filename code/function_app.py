"""
Azure Functions App - Streasury Orchestrator

Aplicación principal que registra todos los blueprints de Azure Functions.
Cada blueprint agrupa funciones relacionadas por dominio funcional.

Blueprints registrados:
- bp_organizador_soportes: Funciones para organizar soportes de pago
- bp_auditor_soportes: Funciones para auditar soportes de pago (futuro)
"""

import azure.functions as func
from config.logs_manager import LogsManager
from functions.organizador_soportes import bp_organizador_soportes

# Inicializar logs
logs_manager = LogsManager()
logs_manager.log_info("Inicializando Azure Functions App - Streasury Orchestrator")

# Crear aplicación principal
app = func.FunctionApp()

# Registrar Blueprint: Organizador de Soportes
app.register_functions(bp_organizador_soportes)
logs_manager.log_info("Blueprint registrado: bp_organizador_soportes")

logs_manager.log_info("Azure Functions App iniciada correctamente")


# ============================================================================
# FUNCIONES REGISTRADAS
# ============================================================================
#
# ORGANIZADOR DE SOPORTES (bp_organizador_soportes):
# ---------------------------------------------------
# 1. OrganizadorSoportes (Timer Trigger)
#    - Schedule: Lunes a Viernes a las 7:00 AM Colombia (12:00 PM UTC)
#    - Cron: "0 0 12 * * 1-5"
#    - Descripción: Ejecuta automáticamente el proceso de organización
#
# ============================================================================
