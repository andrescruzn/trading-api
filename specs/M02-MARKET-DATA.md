# Módulo 2 — Market Data (Datos de Mercado) ✅ COMPLETO

← [Índice de módulos](_ROOT.md)

## Ficha

| Campo | Valor |
|---|---|
| Estado | ✅ Completo |
| Avance (alcance original) | 100 % — 7/7 entregables (tests de services y del scheduler desde el 2026-10-20) |
| Madurez (estimada) | 86 % — ver [Avance](#avance) |
| Tablas | `exchanges`, `symbols`, `timeframes`, `candles` (R/W) |
| Depende de | [M1](M01-AUTH.md) (auth y roles) |
| Lo usan | [M3](M03-FEATURE-ENGINEERING.md), [M5](M05-STRATEGIES.md), [M6](M06-AI-AGENT.md), [M7](M07-BOTS-SIGNALS.md), [M8](M08-ORDERS-EXECUTION.md) y el scheduler (que además corre el ciclo de ejecución de [M7](M07-BOTS-SIGNALS.md)/[M8](M08-ORDERS-EXECUTION.md)) |
| Prefijo API | `/api/exchanges`, `/api/symbols`, `/api/timeframes`, `/api/candles`, `/api/explorer` |
| Frontend | `frontend/src/modules/market` |
| Última revisión | 2026-12-09 (descarga de las velas que faltan tras una caída, perpetuos cripto para los cortos, ranking de perpetuos por fuerza sin signo) |

## Descripción

**En palabras simples:** Es la bodega de datos. Guarda toda la información de los precios de los activos financieros a lo largo del tiempo.

**Qué hace:**
- Opera con **un solo exchange: Binance** (desde el 2026-10-26). La tabla `exchanges` se conserva con esa fila; los demás quedaron desactivados y ya no se crean ni se editan exchanges.
- Registra los **símbolos** de Binance como BTC/USDT o ETH/USDT, y también **perpetuos TradFi** de Binance que siguen el precio del oro, la plata, el petróleo, el gas, el cobre, ETFs (SPY, QQQ) y acciones (NVDA, TSLA, AAPL): `XAU/USDT:USDT`. Desde el 2026-12-09 también los **perpetuos cripto** `BTC/USDT:USDT`, `ETH/USDT:USDT` y `SOL/USDT:USDT`: la venta en corto ([M8](M08-ORDERS-EXECUTION.md)) solo existe en perpetuos, y el spot (`BTC/USDT`) solo compra.
- Registra los **timeframes** (marcos de tiempo) como 1 minuto, 5 minutos, 1 hora, 1 día, etc.
- Almacena **velas OHLCV**: cada vela es un resumen del precio en un período de tiempo (precio de apertura, precio más alto, precio más bajo, precio de cierre y volumen negociado)
- **Explorador de tendencia:** ordena los mercados por la fuerza de su tendencia en velas diarias para elegir dónde crear agentes. Desde el 2026-11-26 cada fila trae además **datos de 24 h en vivo** de Binance (precio, variación, volumen) y la página muestra las **recomendaciones de la IA** ([M6](M06-AI-AGENT.md)).

**Por qué importa:** sin este módulo no hay datos para analizar. Además mantiene las velas al día de forma automática para los bots activos (ver [Scheduler](#scheduler-ingesta-automática)).

## Páginas

Hash routing: la URL real es `/#/<ruta>`.

**Usuario (todos los roles):**
- `/#/market/explorer` — "Explorar mercados": ranking por fuerza de tendencia (velas 1d) con filtro por clase de activo y "Crear agente real" (abre el asistente con el símbolo elegido). Un mercado **bajista de spot** muestra "Solo observación" (en spot no hay cortos); un **perpetuo bajista** sí ofrece "Crear agente real" (se opera en corto) y sube en la lista (desde 2026-12-09). Columnas **Precio**, **24 h** y **Volumen 24 h** en vivo (se refrescan cada minuto; sin exchange, Precio cae al último cierre diario en gris). Encima de la tabla, el panel **Recomendaciones de la IA** ([M6](M06-AI-AGENT.md)): todos ven la última; el super admin ve "Pedir recomendaciones" y "Crear agente real" en cada tarjeta (abre el asistente con mercado y estrategia elegidos). Los admin ven además "Actualizar datos"
- Las velas del símbolo y timeframe de cada agente se ven en su pestaña **Mercado** (`/#/<tipo>-agents/:id`, [M7](M07-BOTS-SIGNALS.md)): solo existen velas para agentes activos, así que no hay visor suelto para el usuario. `/#/market/symbols` redirige a `/#/market/explorer` y `/#/market/candles` al inicio (`/#/dashboard`).

**Admin:**
- `/#/admin/symbols` — Gestionar símbolos
- `/#/admin/timeframes` — Gestionar timeframes
- Sin páginas de velas para el admin: las velas solo importan para el símbolo y timeframe de un agente, así que se ven y se actualizan desde su pestaña **Mercado** ("Actualizar datos", `POST /api/bots/{id}/market/sync` de [M7](M07-BOTS-SIGNALS.md)). `POST /api/candles/fetch` y `/api/candles/ingest` siguen disponibles para el admin solo por API (Swagger) para cargas puntuales.

## Entregables

Tablas: `exchanges`, `symbols`, `timeframes`, `candles`

Entregables:
- Exchanges de solo lectura: solo Binance (el CRUD se quitó el 2026-10-26)
- CRUD symbols (BTC/USDT, ETH/USDT, etc.), siempre en Binance
- CRUD timeframes (1m, 5m, 15m, 1h, 4h, 1d)
- Ingestión de velas OHLCV: manual (endpoint) y/o automática (scheduler)
- Endpoint: `GET /api/candles?symbol_id=…&timeframe_id=…&from_ts=…&to_ts=…`
- Web UI: lista de símbolos, últimas velas en tabla (desde 2026-10-08 en React, `frontend/src/modules/market`)
- ✅ (2026-10-20) Tests unitarios de los services y del scheduler (`tests/market/`, `tests/scheduler/`)
- ✅ Perpetuos TradFi (metales, materias primas, ETFs, acciones) vía ccxt en Binance; clases de activo `commodity` e `index` (2026-10-10)
- ✅ Explorador de tendencia: `GET /api/explorer`, `POST /api/explorer/refresh` y página `/#/market/explorer` (2026-10-10)
- ✅ (2026-10-20) `FetchCandleHistoryService`: últimas N velas del exchange por páginas (1000 por llamada), **sin guardarlas** y sin la vela en formación; lo usa el backtesting de [M5](M05-STRATEGIES.md)
- ✅ (2026-11-26) **Datos de 24 h en vivo en el explorador:** `TickerGateway` / `CcxtTickerGateway` (precio, variación, volumen, máximo y mínimo de 24 h con caché `EXPLORER_TICKERS_TTL_SECONDS`), campos nuevos en `GET /api/explorer` y columnas Precio · 24 h · Volumen 24 h con refresco cada minuto
- ✅ (2026-10-26) **Solo Binance:** `PLATFORM_EXCHANGE_NAME`, `CCXT_EXCHANGE_MAP` con solo `binance`, sin `POST/PUT /api/exchanges` ni página de exchanges; símbolos y cuentas nuevos siempre en Binance; migración `9869015f140f`
- ✅ (2026-12-09) **Velas que faltan tras una caída:** el ciclo incremental del scheduler pide las velas que faltan desde la última guardada + 2 de margen (mínimo 3, tope 1000), en vez de 3 fijas (resuelve [F5.2](_ROOT.md#fase-5--operación-e-infraestructura-posible-cambio-a-futuro-nada-implementado) para los huecos nuevos)
- ✅ (2026-12-09) **Perpetuos cripto** `BTC/USDT:USDT`, `ETH/USDT:USDT`, `SOL/USDT:USDT` en el seed (34 símbolos) para las estrategias en corto, y ranking del explorador por fuerza sin signo en los perpetuos

## Decisiones de diseño

| Decisión | Motivo | Alternativa descartada |
|---|---|---|
| Precios y volúmenes como `DECIMAL(30,12)` y `Decimal(str(valor))` al leer | Evita errores de coma flotante en datos financieros | `float` |
| `bulk_upsert` con `INSERT … ON DUPLICATE KEY UPDATE` sobre `uq_candles_symbol_tf_ts` | La ingesta es idempotente: reintentar o solapar rangos no duplica velas | Insertar y capturar errores de clave duplicada |
| Cada vela se valida con `candle.is_valid_ohlcv()` antes del upsert | Rechaza datos corruptos (high < low, negativos) antes de llegar a la BD | Confiar solo en los `CHECK` de MySQL |
| El exchange de ccxt se resuelve desde `symbol.exchange_id` → nombre en minúsculas (`CCXT_EXCHANGE_MAP`) | Un único símbolo en BD determina el origen del dato | Parámetro `exchange` libre en cada request |
| **Un solo exchange: Binance** (`PLATFORM_EXCHANGE_NAME`, 2026-10-26). Se conserva la tabla `exchanges` con una fila activa; los demás se desactivan (con sus símbolos) sin borrar historia | Decisión del negocio: todo el dinero vive en la billetera de Binance y se opera con todos sus mercados (spot y perpetuos). Mantener la tabla evita tocar las FK de `symbols` y `accounts` | Borrar la tabla y la columna `exchange_id` (migración grande, sin beneficio) · seguir con varios exchanges |
| `exchanges` admite `crypto_exchange` / `broker` / `data_vendor` | Mismo modelo para cripto, metales y forex | Una tabla por tipo de activo |
| Metales, materias primas, ETFs y acciones como **perpetuos TradFi** de Binance (`XAU/USDT:USDT`) | Datos y ejecución en el mismo sitio, 24/7, con el mismo código ccxt: ccxt elige el mercado por el símbolo unificado | Proveedor de datos aparte (yfinance, Twelve Data) + bróker: más código, horarios de mercado y sin ejecución |
| ~~Perpetuos solo en paper~~ → desde el 2026-10-26 **también en live**, a 1x y margen aislado; desde el 2026-12-09 **en largo y en corto** ([M8](M08-ORDERS-EXECUTION.md)); `is_perpetual()` sigue marcando dónde aplica esa lógica (y dónde se permite el corto) | Decisión del negocio: operar todos los mercados de Binance y poder ganar también cuando el precio baja | Mantenerlos en paper · solo largos (lo que había hasta el 2026-12-09) |
| **Perpetuos cripto** (`BTC/USDT:USDT`, `ETH/USDT:USDT`, `SOL/USDT:USDT`) en el seed, junto a su spot (2026-12-09) | El corto solo existe en perpetuos; sin ellos una estrategia bajista de cripto no tendría dónde operar. El spot se conserva para las compras | Convertir los símbolos spot en perpetuos (rompería los agentes que ya los usan) |
| **Incremental = velas que faltan + margen** (`_should_fetch`: `max(3, min(floor(transcurrido / timeframe) + 2, 1000))`, 2026-12-09) | Con 3 velas fijas, cada caída del scheduler de más de 3 timeframes dejaba huecos (≈ 18 % de las velas 1h faltaban en la BD del 2026-12-09) que deforman EMA, ATR y el régimen. El tope de 1000 es lo que Binance devuelve en una llamada | Paginar con `since` hasta llenar (más llamadas, y la retención es de 500) · job aparte que detecte huecos (sigue pendiente) |
| **Ranking del explorador:** en spot `score` con signo (alcistas primero, bajistas al final); en perpetuos `\|score\|` (2026-12-09) | Un perpetuo bajista fuerte se puede operar en corto: es una oportunidad, no algo para dejar al final. En spot no hay cortos | Un solo orden con signo para todos (escondía los perpetuos bajistas) |
| Explorador calculado al vuelo desde `candles` (1d), sin tabla nueva | ~40 símbolos × 250 velas: barato y siempre coherente con las velas | Tabla de métricas precalculadas |
| Datos de 24 h del explorador **en vivo y sin guardar** (`fetch_tickers` de ccxt), con caché en memoria por símbolo (`EXPLORER_TICKERS_TTL_SECONDS`, 30 s) y un cliente ccxt por proceso | Son datos de vista: nadie los usa después. La caché evita multiplicar llamadas cuando varias personas miran la página, y el cliente único evita repetir `load_markets` (spot + futuros, varias peticiones lentas) | Tabla de tickers alimentada por el scheduler · cliente nuevo por request |
| Si el exchange no responde, el explorador **se devuelve igual** con los campos de 24 h en `null` | El ranking sale de la BD y sigue siendo útil; un fallo de red no debe dejar la página vacía | Error 502 en todo el endpoint |
| `strength` = min(ADX/50, 1) × eficiencia de Kaufman (30 d); ADX < 20 → lateral | Exige fuerza y limpieza del movimiento a la vez; comparable entre activos de precios muy distintos | Solo rendimiento %: premia saltos puntuales |
| `timeframes` guarda `seconds` y usa PK `SMALLINT` | El scheduler decide si una vela "venció" comparando segundos | Calcular segundos desde el código del timeframe |
| Datetimes de MySQL se normalizan a UTC con `_as_utc_aware()` | MySQL devuelve datetimes naive | Trabajar con naive y asumir UTC |
| Ingesta manual (`/api/candles/ingest`, máx. 5000 filas) + descarga ccxt (`/api/candles/fetch`) + scheduler | Cubre cargas históricas, uso puntual y mantenimiento automático | Solo scheduler |
| Scheduler deriva el trabajo de los bots activos, **sin tabla nueva** ("Opción B") | Menos esquema; solo se actualizan pares que alguien usa | Tabla de suscripciones por símbolo |
| **Elección de líder con `GET_LOCK` de MySQL** (`SchedulerLock`, lock `trading-app-scheduler`): con varios workers solo el que tiene el lock corre los ciclos; el resto lo reintenta cada `SCHEDULER_INTERVAL_SECONDS` | Cada worker arranca su hilo en el *lifespan*; sin lock se descargarían velas y —con la ejecución automática— se generarían señales y órdenes duplicadas. MySQL libera el lock si el proceso o la conexión mueren | Proceso aparte (sigue recomendado) · lock en Redis (otra dependencia) |
| El scheduler corre el **ciclo de ejecución** (`run_execution_cycle`) después de velas e indicadores | Las señales automáticas necesitan las velas y features de ese mismo ciclo | Un segundo hilo con su propio intervalo |
| Rutas REST bajo `/api` (`settings.API_PREFIX`), como el resto de módulos | La API es headless desde el 2026-10-08; antes iban sin prefijo porque las páginas Jinja vivían en `/market/` y `/admin/` | Prefijo distinto por módulo |
| Paginación en el cliente (`DataTable`) en las tablas de exchanges, symbols, timeframes y market/symbols | Simplicidad; los catálogos son pequeños | Paginación en servidor |
| **Historia para el backtest en memoria** (`FetchCandleHistoryService`), no en `candles` | La retención del scheduler deja ~500 velas por par y un backtest necesita miles; guardarlas llenaría la tabla con datos que nadie más usa | Subir la retención para todos los pares |

## Avance

| Métrica | Valor | Evidencia |
|---|---|---|
| Alcance original | **100 %** (7/7) | CRUD de exchanges/symbols/timeframes, ingesta manual y automática, `GET /api/candles`, UI y tests unitarios de services y scheduler |
| Madurez | **≈ 86 %** | Funcionalidad 100 · Tests 75 · Seguridad 80 · Operación 88 |

- **Operación (88):** el scheduler automatiza fetch + features + retención y corre en un solo proceso aunque haya varios workers (lock de MySQL); hay seed (`database/seeds/market_data.py`). Desde el 2026-12-09 una caída del scheduler ya no deja huecos nuevos (el incremental pide las velas que faltan), pero no hay job que detecte los viejos. Sigue siendo un hilo dentro del proceso web. La madurez no cambia: el arreglo cierra un hueco que ya restaba y queda pendiente la verificación.
- **Tests (75):** 156 tests en `tests/market/` (services, dominio, explorador, mensajes de UI) y 57 en `tests/scheduler/` (`run_cycle`, `_should_fetch`, ciclo de ejecución). Faltan rutas (TestClient), repositorios con BD (`bulk_upsert`, `delete_beyond_retention`) y `SchedulerLock`.
- **Seguridad (80):** escritura solo admin, validación OHLCV (también rechaza NaN/infinito); sin rate limit propio.

## Posibles mejoras

| Prioridad | Mejora | Esfuerzo |
|---|---|---|
| Baja | UI para la carga manual `POST /api/candles/ingest` (hoy solo por API, igual que `/api/candles/fetch`; el usuario descarga desde su agente) | S |
| Media | Ejecutar el scheduler en un proceso/worker dedicado: el *lock* ya evita que corra varias veces (2026-10-19), pero sigue siendo un hilo dentro del proceso web y comparte su CPU con las peticiones | M |
| Media | Tests de `CcxtTickerGateway` (separación spot/perpetuos, caché TTL, `percentage` → fracción, símbolos que Binance ya no lista, fallo del exchange → `{}`) y del `ticker` en `ListTrendExplorerService` | S |
| Media | Tests de `SchedulerLock` y de los repositorios con BD (`bulk_upsert`, `delete_beyond_retention`); tests de rutas con TestClient (`execution_cycle` ya cubierto, 2026-10-20) | S |
| Media | Job de verificación de huecos en la ventana de retención (el incremental ya pide las velas que faltan desde el 2026-12-09, pero los huecos viejos solo se rellenan con "Actualizar datos" del agente, que descarga 500) | S |
| Media | La retención por defecto (500 velas) limita el histórico disponible para datasets/backtesting de [M5](M05-STRATEGIES.md); separar retención operativa de histórico | M |
| Media | Proveedor de datos no-ccxt (yfinance / Twelve Data) para forex e índices reales: capa de proveedores en `FetchCandlesService`, horario de mercado en el scheduler y `vol_rel` con volumen 0 | L |
| Media | Perpetuos en live: apalancamiento > 1x ([M8](M08-ORDERS-EXECUTION.md); precisión y `contractSize` resueltos el 2026-10-26, cortos a 1x el 2026-12-09) | L |
| Baja | Paginación y filtros en servidor para catálogos grandes | S |

## Fuera de alcance y pendientes conocidos

- Datos en tiempo real por WebSocket (velas por polling; los datos de 24 h del explorador también, cada minuto desde el front).
- Order book, trades y ticks (solo OHLCV).

## Detalle técnico

### Tablas en BD
| Tabla | Uso | Notas |
|-------|-----|-------|
| `exchanges` | Exchanges, brokers, data vendors | UNIQUE `name`; type: crypto_exchange/broker/data_vendor |
| `symbols` | Pares de Binance (BTC/USDT, XAU/USDT:USDT…) | UNIQUE (exchange_id, symbol); asset_class: crypto/metal/commodity/index/etf/stock/forex (revisión `m02 asset_class commodity index`) |
| `timeframes` | Marcos temporales | PK es `SMALLINT`; UNIQUE `code`; tiene `seconds` |
| `candles` | Velas OHLCV | UNIQUE (symbol_id, timeframe_id, ts); bulk upsert vía ON DUPLICATE KEY UPDATE |

### Seed de datos
Archivo: `database/seeds/market_data.py` (`uv run python -m database.seeds market_data`)
- 1 exchange: Binance
- 14 timeframes: 1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d, 3d, 1w
- 34 símbolos de Binance: 18 cripto spot (BTC, ETH, BNB, SOL, XRP, ADA, DOGE, AVAX, LINK, DOT, POL, UNI, ATOM, LTC, BCH, TRX, NEAR, SUI), `PAXG/USDT` (oro tokenizado, spot), 3 perpetuos cripto `BTC/USDT:USDT`, `ETH/USDT:USDT`, `SOL/USDT:USDT` (crypto; desde 2026-12-09, para las estrategias en corto) y 12 perpetuos TradFi `X/USDT:USDT`: XAU, XAG, XPT, XPD (metal), CL, NATGAS, COPPER (commodity), SPY, QQQ (etf), NVDA, TSLA, AAPL (stock). En una BD existente hay que volver a correr el seed (`uv run python -m database.seeds market_data`) para que aparezcan los perpetuos cripto
- La migración m02 desactiva los 5 símbolos viejos de TradingView (sin descarga) y `MATIC/USDT` (renombrado a POL); `9869015f140f` (m02 solo binance) desactiva Bybit, Kraken, Coinbase, Bitget, OKX y TradingView con sus símbolos y pasa todas las cuentas a Binance.

### Modelos ORM (`app/modules/market/infrastructure/`)
| Archivo | Clase | Tabla |
|---------|-------|-------|
| `exchange_model.py` | `ExchangeModel` | `exchanges` |
| `symbol_model.py` | `SymbolModel` | `symbols` |
| `timeframe_model.py` | `TimeframeModel` | `timeframes` |
| `candle_model.py` | `CandleModel` | `candles` |

Registrados en: `app/extensions/db/models_registry.py`

### Repositorios (`app/modules/market/`)
| Domain (interfaz) | Infrastructure (impl) |
|-------------------|-----------------------|
| `domain/exchange_repository.py` | `infrastructure/exchange_repository_impl.py` |
| `domain/symbol_repository.py` | `infrastructure/symbol_repository_impl.py` |
| `domain/timeframe_repository.py` | `infrastructure/timeframe_repository_impl.py` |
| `domain/candle_repository.py` | `infrastructure/candle_repository_impl.py` |
| `domain/ticker_gateway.py` (`Ticker`, `TickerGateway`; no es repositorio: lee el exchange) | `infrastructure/ccxt_ticker_gateway.py` (`CcxtTickerGateway`) |

### Servicios (`app/modules/market/services/`)
| Subdir | Servicios |
|--------|-----------|
| `exchanges/` | `list_exchanges_service.py`, `create_exchange_service.py`, `update_exchange_service.py` |
| `symbols/` | `list_symbols_service.py`, `create_symbol_service.py`, `update_symbol_service.py` |
| `timeframes/` | `list_timeframes_service.py`, `create_timeframe_service.py` |
| `candles/` | `list_candles_service.py`, `ingest_candles_service.py`, `fetch_candles_service.py` (acepta `client_cache` para reutilizar el cliente ccxt en lotes) |
| `explorer/` | `trend_metrics.py` (función pura: ADX, eficiencia, ATR %, rendimientos, dirección, fuerza), `list_trend_explorer_service.py` (recibe un `ticker_gateway` opcional; `TrendRow.ticker`; orden `_sort_key`: `score` en spot, `\|score\|` en perpetuos, desempate por `strength`, sin métricas al final), `refresh_explorer_candles_service.py` |

`ListTrendExplorerService` también lo usa [M6](M06-AI-AGENT.md) (`GenerateMarketRecommendationsService`) para armar los candidatos que recibe la IA.

Provider: `app/modules/market/providers/market_provider.py` → `MarketServiceFactory`

### Endpoints REST
| Método | Ruta | Auth | Nota |
|--------|------|------|------|
| GET | `/api/exchanges` | token (cualquier user) | Filtros: is_active |
| POST | `/api/exchanges` | admin | Crea exchange |
| PUT | `/api/exchanges/{id}` | admin | Actualiza exchange |
| GET | `/api/symbols` | token | Filtros: exchange_id, asset_class, is_active |
| POST | `/api/symbols` | admin | Crea símbolo |
| PUT | `/api/symbols/{id}` | admin | Actualiza símbolo |
| GET | `/api/timeframes` | token | Lista todos |
| POST | `/api/timeframes` | admin | Crea timeframe |
| GET | `/api/candles` | token | Params: symbol_id, timeframe_id, from_ts, to_ts, limit (max 1000) |
| POST | `/api/candles/ingest` | admin | Bulk upsert de velas (max 5000 rows por request) |
| POST | `/api/candles/fetch` | admin | Descarga OHLCV del exchange con ccxt |
| GET | `/api/explorer` | token | Ranking por tendencia (velas 1d). Filtro: asset_class. Solo símbolos activos con `supports_auto_fetch`. Cada fila trae además `price`, `change_24h` (fracción), `volume_24h` (USDT), `high_24h`, `low_24h`, `ticker_ts` del exchange, o `null` si no respondió |
| POST | `/api/explorer/refresh` | admin | Descarga velas 1d de todos esos símbolos (incluida la del día en curso) |

Routers registrados en `app/app_factory.py` (dentro de `api_routers`, montados con `prefix=settings.API_PREFIX`):
```python
from app.modules.market.rest import exchanges_router, symbols_router, timeframes_router, candles_router, explorer_router
```

### Frontend (`frontend/src/modules/market/`)
| Ruta | Archivo de ruta | Página |
|-----|----------|----|
| `/#/market/explorer` | `routes/_app/market/explorer.lazy.tsx` | `pages/explorer.tsx` (`useTrendExplorerQuery` con `refetchInterval` de 60 s, `useRefreshExplorerMutation`) + `components/ai-recommendations-panel.tsx` (recomendaciones de [M6](M06-AI-AGENT.md)) |
| `/#/market/symbols`, `/#/market/candles` | `routes/_app/market/{symbols,candles}.tsx` | Redirecciones (a `/market/explorer` y `/dashboard`) |
| `/#/admin/exchanges` | `routes/_app/admin/exchanges.tsx` | Redirección a `/admin/symbols` (página quitada el 2026-10-26) |
| `/#/admin/symbols` | `routes/_app/admin/symbols.lazy.tsx` | `pages/admin-symbols.tsx` + `components/symbol-form-dialog.tsx` |
| `/#/admin/timeframes` | `routes/_app/admin/timeframes.lazy.tsx` | `pages/admin-timeframes.tsx` |
| — (pestaña Mercado de `/#/<tipo>-agents/:id`, [M7](M07-BOTS-SIGNALS.md)) | — | `components/candles-table.tsx` (`CandlesTable`) |

- Recomendaciones de la IA: `api/recommendations.api.ts`, `hooks/use-recommendation-queries.ts` (`useLatestRecommendationQuery`) y `hooks/use-recommendation-mutations.ts` (`useGenerateRecommendationsMutation`). Viven en `market` porque solo se muestran en el explorador; el backend es de [M6](M06-AI-AGENT.md).
- Volumen abreviado con `formatCompactNumber` (`shared/lib/format.ts`, `es-CO`: `980000` → `980 k`, `1234567` → `1,2 M`, `1.2e9` → `1200 M`, `45e9` → `45 mil M`).
- API: `api/market.api.ts`; queries `hooks/use-market-queries.ts` (`useSymbolsQuery`, `useTimeframesQuery`, `useCandlesQuery`, reutilizadas por dashboard, features, bots, orders…); mutations `hooks/use-market-mutations.ts`; etiquetas `lib/market-labels.ts`.
- Las páginas admin están bajo `_app/admin.tsx` (`AdminGuardLayout`: sin rol admin → `/dashboard`); la API responde 403 a quien no es admin.

### Endpoint de descarga ccxt
- `POST /api/candles/fetch` → `FetchCandlesService` → usa ccxt para descargar OHLCV del exchange real
- Exchange se resuelve desde `symbol.exchange_id` → busca en DB → mapea a ccxt id (lowercase)
- Schema: `FetchCandlesRequest(symbol_id, timeframe_id, limit)`
- Soporta solo binance (`CCXT_EXCHANGE_MAP` en `domain/ccxt_exchanges.py`, compartido con `live_executor.py` y la billetera)
- Perpetuos: el símbolo unificado (`XAU/USDT:USDT`) basta para que ccxt use el mercado de futuros; no hace falta `defaultType`.

### Scheduler (ingesta automática)

> Añadido el 2026-10-07 a partir del código (`app/modules/scheduler/`); no figuraba en el antiguo MODULES_MAP.

| Archivo | Qué hace |
|---|---|
| `scheduler_runner.py` | Hilo `trading-scheduler` (`daemon=True`) con `threading.Event` de parada; `start()` / `stop()` se enganchan al *lifespan* de FastAPI en `app_factory.py`. En cada vuelta: `lock.acquire()` → (si es líder) `refresh_explorer()` cada 24 h → `run_cycle()` → `run_execution_cycle()`; al parar, `lock.release()` |
| `scheduler_service.py` | `run_cycle()`: un ciclo completo de actualización · `refresh_explorer()`: velas 1d del explorador |
| `scheduler_lock.py` | `SchedulerLock`: `GET_LOCK('trading-app-scheduler', 0)` en una conexión propia que se mantiene abierta mientras el proceso sea líder; cada ciclo confirma `IS_USED_LOCK(...) = CONNECTION_ID()` (además mantiene viva la conexión); si falla la verificación, se omite el ciclo |
| `execution_cycle.py` | `run_execution_cycle()`, en este orden: señales automáticas por vela cerrada, caducidad de pendientes, reconciliación de órdenes live con el exchange, protección SL/TP y polling de Telegram. Detalle en [M7](M07-BOTS-SIGNALS.md#ciclo-de-ejecución-del-scheduler-appmodulesschedulerexecution_cyclepy) |

Ciclo (`run_cycle`):
1. Lee bots con `status IN ('running','paused')`; si no hay ninguno, omite el ciclo. Por eso **iniciar un agente es lo que pone a andar la descarga de datos** de su símbolo.
2. Agrupa pares únicos `(symbol_id, timeframe_id)` y decide si hace falta fetch (`_should_fetch`): sin velas → carga inicial de **500**; última vela vencida (`ahora − ts ≥ seconds`) → incremental de **las velas que faltan + 2** (`max(3, min(floor((ahora − ts) / seconds) + 2, 1000))`, desde 2026-12-09; antes 3 fijas); vigente → nada. Ejemplo: 10 h caído en 1h → pide 12.
3. Descarga con `MarketServiceFactory(session).fetch_candles()` (una sesión por operación; un fallo no detiene los demás).
4. Limpia velas más antiguas que la retención con `CandleRepository.delete_beyond_retention()` (`DELETE` con subconsulta doble por la restricción de MySQL).
5. Para cada tripla `(symbol_id, timeframe_id, feature_set_id)` con velas nuevas **o con features atrasadas** (la última feature de esa tripla es anterior a la última vela, o no hay ninguna), recalcula features con `FeatureServiceFactory(...).calculate_features()` ([M3](M03-FEATURE-ENGINEERING.md)) y limpia `candle_features` más allá de la retención. Así un agente nuevo sobre un par que ya estaba al día (o con otro conjunto de indicadores) tiene datos en ≤ 1 ciclo, sin esperar a la siguiente vela.
6. Si no hubo nada que descargar ni features atrasadas, el ciclo termina sin más trabajo.

Settings (`app/common/config/settings.py`):
```
SCHEDULER_ENABLED=true              # false para tests / entorno manual (default: true)
SCHEDULER_INTERVAL_SECONDS=60       # segundos entre ciclos (default: 60)
SCHEDULER_RETENTION_CANDLES=500     # velas a conservar por par (default: 500)
```
Explorador (datos de 24 h, no los toca el scheduler):
```
EXPLORER_TICKERS_TTL_SECONDS=30     # segundos que se reutilizan precio/variación/volumen de 24 h (mínimo 10)
```

Explorador: `scheduler_runner` llama a `refresh_explorer()` al arrancar y luego cada 24 h (`time.monotonic`), aparte de `run_cycle()` porque necesita datos de todos los símbolos aunque no haya agentes. Sin `force` solo descarga los símbolos cuya última vela 1d tiene un día o más.

Desde 2026-10-19, después de `run_cycle()` el scheduler corre `run_execution_cycle()`: **genera señales** para los agentes en modo Con aprobación / Automático, ejecuta las automáticas, caduca las pendientes, sincroniza con el exchange las órdenes live abiertas (reconciliación) y cierra posiciones por stop loss / take profit ([M7](M07-BOTS-SIGNALS.md), [M8](M08-ORDERS-EXECUTION.md)). Los agentes en modo Manual siguen como antes: el scheduler solo les mantiene velas y features.

## Gotchas críticos

- **ccxt:** versión fijada en `pyproject.toml` (`ccxt==4.4.96`).
- **Scheduler que "no hace nada" con varios workers:** es lo esperado en los que no son líder (solo uno tiene el lock). Si **ninguno** trabaja, buscar en el log `[Scheduler] No se pudo verificar el lock` (conexión a MySQL) y comprobar que nadie más tenga `trading-app-scheduler` (`SELECT IS_USED_LOCK('trading-app-scheduler')`).
- **Dos entornos sobre la misma BD** (p. ej. dos máquinas de desarrollo) comparten el lock: solo uno de los dos corre el scheduler.
- **Símbolos sin descarga automática:** solo Binance (`CCXT_EXCHANGE_MAP` en `domain/ccxt_exchanges.py`) se descarga solo; los símbolos de los exchanges desactivados quedan con `supports_auto_fetch = false`. `GET /api/symbols` devuelve `supports_auto_fetch` y el asistente de agentes ([M7](M07-BOTS-SIGNALS.md)) solo ofrece esos símbolos. Los de TradingView (`data_vendor`) nunca reciben velas: por eso el seed ya no los crea y la migración m02 los desactiva.
- **`SPX/USDT:USDT` no es el S&P 500:** en Binance es la memecoin SPX6900. Para el índice usar `SPY`.
- **`MATIC/USDT` ya no existe** (renombrado a `POL/USDT`): ccxt responde `BadSymbol`.
- **Perpetuos y volumen:** los perpetuos TradFi traen volumen real, así que `vol_rel` funciona; un proveedor de forex sin volumen lo dejaría en `NaN`.
- **Perpetuos en live (2026-10-26):** permitidos a 1x, en largo y desde el 2026-12-09 también en corto; uno por cuenta y símbolo (`BOT_PERPETUAL_LIVE_TAKEN`, [M7](M07-BOTS-SIGNALS.md)). Detalle en [M8](M08-ORDERS-EXECUTION.md).
- **Huecos viejos de velas (2026-12-09):** el incremental nuevo solo cubre las caídas a partir de ahora. Síntoma: indicadores y régimen raros en un agente que ya existía (en la BD del 2026-12-09 faltaba ≈ 18 % de las velas 1h) → causa: caídas anteriores, cuando se pedían 3 velas fijas → solución: **Actualizar datos** en la pestaña Mercado del agente (descarga 500 velas y recalcula los indicadores).
- **`BTC/USDT` no es `BTC/USDT:USDT`:** son dos símbolos distintos (spot y perpetuo) con velas propias. Una estrategia en corto solo funciona sobre el perpetuo (`AGENT_SHORT_NEEDS_PERPETUAL` / `BOT_SHORT_NEEDS_PERPETUAL`, [M6](M06-AI-AGENT.md), [M7](M07-BOTS-SIGNALS.md)).
- **Falta la fila Binance** (BD sin el seed `market_data`): crear una cuenta o un símbolo responde 409 `PLATFORM_EXCHANGE_MISSING`. La migración `9869015f140f` la crea si no existe.
- Resueltos con la migración a React (2026-10-08): CSP por prefijo web (`_is_web_route`), clases `.page-header`/`.pagination` de `app.css` y el redirect admin por `role_id` de la cookie ya no aplican (ver [M1](M01-AUTH.md)).

- **Filas del exchange con precio nulo o NaN** (corregido el 2026-10-20): `Decimal(str(None))` y las comparaciones con `Decimal('NaN')` lanzan `InvalidOperation`. Antes, una sola fila así hacía fallar la descarga entera del par (y en el scheduler el par quedaba sin velas nuevas). Ahora la conversión vive en `candle_from_ccxt_row()` (`domain/candle_entity.py`, la usan `FetchCandlesService` y `FetchCandleHistoryService`) y descarta esas filas, e `is_valid_ohlcv()` exige valores finitos.
- `is_valid_ohlcv()` no comprueba que `open`/`close` estén entre `low` y `high` (solo high ≥ low y no negativos).
- **Tickers: spot y perpetuos no van juntos.** `fetch_tickers` de ccxt lanza `BadRequest ("symbols must be of the same type")` si una llamada mezcla `BTC/USDT` y `XAU/USDT:USDT`; `CcxtTickerGateway` hace una llamada por tipo (con `is_perpetual()`). La de perpetuos descarga todos los tickers USDⓈ-M de Binance y ccxt filtra los pedidos.
- **Tickers: `percentage` viene en %** (2.5 = +2,5 %), no en fracción; el gateway lo divide entre 100 para que `change_24h` siga la convención de `ret_30d`.
- **Tickers: un símbolo que Binance dejó de listar** haría fallar el lote entero; el gateway filtra contra `load_markets()` antes de pedirlos.
- **Tickers siempre de producción:** el cliente público del explorador nunca usa la testnet (son precios de referencia), ni siquiera para los agentes sandbox.

### Patrones clave M2
- `Decimal(str(model.tick_size))` — para convertir NUMERIC a Decimal sin errores float
- `bulk_upsert` en candles usa `sqlalchemy.text()` con `INSERT ... ON DUPLICATE KEY UPDATE`
- `_as_utc_aware()` en candle repo para normalizar datetimes de MySQL (naive → UTC aware)
- Ingestión: valida cada vela con `candle.is_valid_ohlcv()` antes del upsert

## Tests

Desde el 2026-10-20. Unitarios sin BD ni red: repositorios `MagicMock`, cliente ccxt falso (por `client_cache` / `client_factory` o `monkeypatch`), `utc_now` fijo. Correr: `uv run python -m pytest tests/market tests/scheduler -q`.

| Archivo | Tests | Qué cubre |
|---|---:|---|
| `tests/market/test_market_domain.py` | 44 | `is_perpetual`, `ccxt_id_for` / `supports_auto_fetch` (solo Binance, sin importar mayúsculas), `Candle.is_valid_ohlcv` (high < low, negativos, NaN, infinito), tipos de exchange, clases de activo, timeframe válido |
| `tests/market/test_catalog_services.py` | 13 | Listar exchanges; crear (siempre en Binance, `PLATFORM_EXCHANGE_MISSING`) y editar símbolos; timeframes: `*_INVALID_*` (422), duplicados (409), no encontrado (404), commit solo en éxito, actualización parcial |
| `tests/market/test_candle_services.py` | 29 | Ingesta (Decimal, volumen por defecto, `row_index` en `CANDLES_INVALID_ROW` / `CANDLES_INVALID_OHLCV`, NaN), `ListCandles` (límite 1–1000), `FetchCandles` (conversión, filas inválidas o nulas descartadas, errores ccxt → 422/503/502, `client_cache`) |
| `tests/market/test_fetch_candle_history_service.py` | 15 | Historia del backtest: `since` = ahora − bars × timeframe, paginado, sin duplicados, sin vela en formación, solo las últimas `bars`, tope de 20 páginas, errores |
| `tests/market/test_trend_explorer.py` | 28 | `compute_trend_metrics` con series de números conocidos (recta: ADX 100, eficiencia 1, fuerza 100; patrón +2/−1: eficiencia 1/3, fuerza = ADX/50 × 1/3 × 100 ≈ 22,28; zigzag: lateral; ADX < 20 fuerza lateral), helpers; orden del ranking; refresco (límite = días que faltan + 2, `force`, fallos aislados, un `client_cache` por lote) |
| `tests/market/test_market_error_messages.py` | 18 | Todo código de error de los servicios tiene texto en su `error_messages.py` |
| `tests/scheduler/test_scheduler_service.py` | 14 | `_should_fetch` (500 / las que faltan + 2, mínimo 3 / nada; 2 h de retraso en 1h → 4) y `run_cycle`: un fetch por par, features por tripla (velas nuevas o atrasadas), limpieza con la retención, fallos aislados |
| `tests/scheduler/test_execution_cycle.py` | 43 | Ciclo de ejecución salvo alertas (ver [M9](M09-ALERTS.md)): orden de los pasos, agentes elegibles, vela cerrada a analizar (timeframe mínimo, datos viejos > 2 timeframes, features de esa vela, señal ya existente, ts naive de MySQL), tope diario por dueño, auto ejecuta / approval espera, `IntegrityError` → rollback, caducar, reconciliar, proteger y Telegram en polling |

`execution_mode_rules` (de [M7](M07-BOTS-SIGNALS.md)) está en `tests/bots/test_execution_mode_rules.py` (23 tests).

**Sin cubrir:** rutas REST (TestClient), repositorios contra MySQL (`bulk_upsert`, `delete_beyond_retention`, `get_latest_ts`), `SchedulerLock`, `scheduler_runner`, `refresh_explorer()` (envoltorio con logs) y `CcxtTickerGateway` (los 28 tests del explorador siguen pasando: el `ticker_gateway` es opcional).

## Riesgos

- Datos de exchange incorrectos o incompletos alimentan a [M3](M03-FEATURE-ENGINEERING.md), [M6](M06-AI-AGENT.md) y [M8](M08-ORDERS-EXECUTION.md) (el `PaperExecutor` usa la última vela como precio de ejecución).
- Límites de peticiones de los exchanges (ccxt) si hay muchos bots activos en pares distintos.
- Scheduler dentro del proceso web: trabajo bloqueante en el mismo proceso (la duplicación con varios workers se resolvió con el lock). Si el líder cae, otro worker lo releva en su siguiente ciclo; mientras tanto no hay reconciliación ni protección por ciclo (en live el SL nativo sigue en el exchange, el TP no) ([M8](M08-ORDERS-EXECUTION.md)).

## Historial

- **2026-01** — Seed inicial: 7 exchanges, 14 timeframes y 24 símbolos (`seeds/seed_market_data.sql`).
- **2026-03** — `POST /candles/fetch` con ccxt; paginación cliente en tablas; fix de CSP para `/market/` y `/admin/`.
- **Posterior** — Scheduler de ingesta automática con retención de velas.
- **2026-10-07** — El scheduler deja de usar SQL crudo y modelos ORM: usa `BotRepository.list_by_statuses`, `CandleRepository.get_latest_ts` / `delete_beyond_retention` y `CandleFeatureRepository.delete_beyond_retention`; el commit lo hace el repositorio.
- **2026-10-08** — API headless (/api), páginas migradas a React (frontend/).
- **2026-10-10** — Perpetuos TradFi (oro, plata, platino, paladio, petróleo, gas, cobre, SPY, QQQ, NVDA, TSLA, AAPL) en el seed; clases `commodity` e `index` (migración m02, que además desactiva TradingView y MATIC); `MATIC`→`POL` + TRX, NEAR, SUI, PAXG; explorador de tendencia (`/api/explorer`, página Explorar mercados, refresco diario en el scheduler); perpetuos bloqueados en live; mapa ccxt único (sin copia en `live_executor.py`).
- **2026-10-19** — Scheduler con elección de líder por `GET_LOCK` de MySQL (`scheduler_lock.py`): corre una sola vez aunque haya varios workers. Tras cada ciclo de velas corre el ciclo de ejecución (`execution_cycle.py`: señales automáticas, caducidad, SL/TP, Telegram).
- **2026-10-08** — Scheduler: recalcula features atrasadas aunque no haya velas nuevas. `CCXT_EXCHANGE_MAP` movido al dominio (`ccxt_exchanges.py`) y `supports_auto_fetch` en la respuesta de símbolos. Páginas de usuario movidas a la sección "Explorar" del menú.
- **2026-10-19** — El ciclo de ejecución suma la **reconciliación de órdenes** ([M8](M08-ORDERS-EXECUTION.md)): señales automáticas → caducar → reconciliar → proteger posiciones → Telegram.
- **2026-10-19** — Velas centradas en el agente: Símbolos y Velas salen del menú del usuario (las velas se ven en la pestaña **Mercado** del agente, con "Actualizar datos"); se retira la página admin "Descargar velas" (el endpoint queda solo por API); la tabla se extrae a `components/candles-table.tsx`. Datos de mercado (admin) queda en Exchanges · Símbolos · Timeframes · Conjuntos de indicadores.
- **2026-10-20** — `FetchCandleHistoryService` (historia paginada del exchange sin guardar) para el backtesting.
- **2026-10-26** — **Solo Binance:** la plataforma opera con un único exchange. Sin alta ni edición de exchanges (API y página), símbolos y cuentas siempre en Binance, seeds solo con Binance (31 símbolos) y migración `9869015f140f` que desactiva los demás exchanges y sus símbolos.
- **2026-11-26** — Explorador con **datos de 24 h en vivo** (`TickerGateway` / `CcxtTickerGateway`, caché `EXPLORER_TICKERS_TTL_SECONDS`): columnas Precio · 24 h · Volumen 24 h con refresco cada minuto; si el exchange no responde, el ranking sale igual. La página suma el panel de **recomendaciones de la IA** ([M6](M06-AI-AGENT.md)).
- **2026-10-20** — Tests unitarios de M2 y del scheduler (`tests/market/`, `tests/scheduler/`: 213 tests). Destaparon un bug, corregido: una fila del exchange con precio nulo o NaN lanzaba `InvalidOperation` y tumbaba la descarga del par; ahora se descarta (`candle_from_ccxt_row`, `is_valid_ohlcv` con valores finitos).
- **2026-12-09** — **Velas que faltan y cortos:** `_should_fetch` pide las velas que faltan + 2 (mínimo 3, tope 1000) en vez de 3 fijas (los huecos viejos se rellenan con "Actualizar datos"); seed con los perpetuos cripto `BTC/USDT:USDT`, `ETH/USDT:USDT`, `SOL/USDT:USDT` (34 símbolos) para las estrategias en corto; el explorador ordena los perpetuos por `|score|` y deja crear agentes en perpetuos bajistas (los de spot siguen en "Solo observación"). Motivo: el diagnóstico del 2026-12-09 ([M7](M07-BOTS-SIGNALS.md#historial)) encontró ≈ 18 % de velas 1h faltantes y un mercado en caída que solo se podía operar en corto.
