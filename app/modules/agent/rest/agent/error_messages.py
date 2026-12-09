# -*- coding: utf-8 -*-

# ======================================================================
# app/modules/agent/rest/agent/error_messages.py
#
# Mensajes de usuario para cada código de error del agente.
# El Service retorna el código; la capa REST decide el mensaje.
# ======================================================================

AGENT_ERROR_MESSAGES: dict[str, str] = {
    "AGENT_STRATEGY_NOT_FOUND": "Estrategia no encontrada.",
    "AGENT_ACCOUNT_NOT_FOUND":  "Cuenta no encontrada.",
    "AGENT_SYMBOL_NOT_FOUND":   "Símbolo no encontrado.",
    "AGENT_TIMEFRAME_NOT_FOUND":"Timeframe no encontrado.",
    "AGENT_NO_CANDLE_DATA":     "No hay velas guardadas para ese símbolo y timeframe. Descárgalas primero en Descargar velas.",
    "AGENT_NO_FEATURES":        "No hay indicadores calculados para ese símbolo, timeframe y conjunto de indicadores. Calcúlalos primero.",
    "AGENT_FEATURE_SET_INCOMPATIBLE": "Ese conjunto de indicadores no calcula todo lo que pide la estrategia. Elige uno compatible.",
    "AGENT_NO_FUND_CAPITAL": (
        "Este agente opera con el dinero del fondo y no tiene capital asignado. "
        "Ábrelo al fondo y asígnale dinero desde la pestaña Fondo del agente."
    ),
    "AGENT_NO_BALANCE":         "La cuenta no tiene balance en su moneda base. Registra un balance en Mis cuentas primero.",
    "AGENT_LLM_CALL_FAILED":    "No pudimos contactar a la IA. Inténtalo de nuevo en unos minutos.",
    "AGENT_LLM_PARSE_ERROR":    "La IA respondió en un formato inesperado. Inténtalo de nuevo.",
    "AGENT_SHORT_NEEDS_PERPETUAL": (
        "Esta estrategia vende en corto y eso solo se puede en un perpetuo. "
        "Usa un símbolo terminado en :USDT, por ejemplo BTC/USDT:USDT."
    ),
}
