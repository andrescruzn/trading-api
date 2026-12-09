# Prueba del circuito live en testnet

Antes del primer peso real hay que ver el circuito live funcionando contra la **testnet** de Binance (el único exchange de la plataforma). Hay dos niveles: el script (solo el ejecutor, sin BD) y la prueba completa en la app.

> Las claves de testnet se crean en el sitio de testnet de Binance (Spot: <https://testnet.binance.vision>). Las de producción no funcionan en la testnet ni al revés.

## 1. Script del ejecutor (5 minutos)

Prueba el `LiveExecutor` real: compra, consulta, stop loss nativo, cancelación de una límite y venta. No usa la BD.

```bash
TESTNET_EXCHANGE=binance \
TESTNET_API_KEY=<clave de testnet> \
TESTNET_API_SECRET=<secreto de testnet> \
TESTNET_SYMBOL=BTC/USDT \
TESTNET_QTY=0.001 \
uv run python -m scripts.testnet_check --yes
```

Debe terminar con "Listo: el circuito live respondió en la testnet." Anota el resultado de cada paso; si el paso 3 dice "SL nativo no disponible", ese exchange queda protegido solo por el scheduler.

## 2. Circuito completo en la app

Desde el 2026-12-01 la testnet se prueba con **agentes sandbox**, que conviven con los reales: no hace falta cambiar nada de la billetera de producción. Configura el `.env` del backend y reinicia la API:

```
BINANCE_TESTNET_API_KEY=...   # claves de la testnet (las de producción siguen en BINANCE_API_KEY)
BINANCE_TESTNET_API_SECRET=...
ORDER_MAX_NOTIONAL=200        # tope bajo mientras se prueba (aplica también a los reales)
ORDER_NATIVE_STOP_LOSS=true
```

Para perpetuos, las claves deben ser de la testnet de Futuros (testnet.binancefuture.com); las de Spot no sirven allí.

Los agentes sandbox no entran al fondo: operan con el monto que se escribe al crearlos. El fondo (depósitos, asignaciones, liquidaciones, retiros) se prueba en producción con montos mínimos.

| # | Paso | Qué comprobar |
|---|---|---|
| 1 | Abrir **Agentes sandbox** → **Crear agente sandbox** | El paso "Con qué dinero" explica la testnet y pide el monto (sin claves de testnet, el agente no se crea: "Faltan las claves de la testnet…") |
| 2 | Crear el **agente sandbox** con un monto (p. ej. 1.000 USDT) e iniciarlo; en Mercado, "Actualizar datos" | Aparecen velas e indicadores; el badge dice **Sandbox** |
| 3 | Orden manual: compra a mercado pequeña con stop loss y take profit | Orden `filled`; en Posiciones, "Protección automática" y "El stop loss está como orden en el exchange"; en Órdenes, una orden stop `sent` |
| 4 | En la testnet, ver la orden stop abierta | Mismo precio y cantidad |
| 5 | Cancelar esa orden stop desde la app | Queda `canceled`; la posición conserva el SL (lo vigila el scheduler) |
| 6 | Orden límite de compra muy por debajo del precio | Queda `sent` (abierta) |
| 7 | Cancelarla desde la app | Queda `canceled`; en la testnet ya no aparece |
| 8 | Vender la posición (orden manual) | Se cancela antes cualquier SL nativo; posición en 0 |
| 9 | Modo **Con aprobación**: esperar una señal BUY y aprobarla | Orden ejecutada y SL nativo colocado |
| 10 | Repetir el paso 3 con niveles cercanos (TP a +1 %, SL a −0,5 %) y esperar a que una vela toque el TP | El scheduler vende por TP y cancela antes el SL nativo |
| 11 | Apagar la API 2 ciclos con una límite abierta que se ejecute en la testnet; encenderla | La reconciliación registra el fill tardío |
| 12 | `TRADING_ENABLED=false` y crear una orden | Rechazada: "El envío de órdenes está detenido…" |

Al terminar puedes dejar las claves de testnet puestas (los agentes reales no las usan) o vaciarlas para que no se puedan crear agentes sandbox, y anota en `specs/M08-ORDERS-EXECUTION.md` (Avance → Tests) qué exchange se probó y con qué resultado.
