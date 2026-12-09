# Módulo 5 — Strategies (Estrategias) ✅ COMPLETO

← [Índice de módulos](_ROOT.md)

## Ficha

| Campo | Valor |
|---|---|
| Estado | ✅ Completo |
| Avance (alcance original) | 100 % — 7/7 entregables (tests unitarios desde el 2026-10-20) |
| Madurez (estimada) | 78 % — ver [Avance](#avance) |
| Tablas | `strategies`, `datasets` (R/W) |
| Depende de | [M1](M01-AUTH.md); conceptualmente de [M3](M03-FEATURE-ENGINEERING.md) (los indicadores que usan las reglas) |
| Lo usan | [M6](M06-AI-AGENT.md) (Prompt Maestro; niveles con `domain/trade_levels.py`), [M7](M07-BOTS-SIGNALS.md) (cada bot referencia una estrategia; dirección y niveles al crear el agente) |
| Prefijo API | `/api/strategies`, `/api/datasets` |
| Frontend | `frontend/src/modules/strategies` |
| Última revisión | 2026-12-09 (dirección largo/corto, niveles SL/TP compartidos con el agente, backtest en corto, estrategias nuevas) |

## Descripción

**En palabras simples:** Es el libro de reglas. Define exactamente cuándo el sistema debe considerar entrar o salir de una operación.

**Qué hace:**
- Guarda estrategias de trading con sus reglas configurables (¿en qué timeframe operar? ¿qué indicadores necesita? ¿tendencia o rango lateral?)
- Dos tipos principales:
  - **Trend-following** (seguir tendencia): opera cuando el precio está haciendo máximos más altos
  - **Mean-reversion** (reversión a la media): opera cuando el precio se aleja mucho de su promedio y se espera que regrese
- Valida coherencia tipo ↔ régimen: trend_following acepta trend_up/trend_down; mean_reversion acepta sideways
- Desde el 2026-12-09 cada estrategia tiene **dirección**: compra (`long`) o **venta en corto** (`short`, gana si el precio baja; solo en perpetuos), y define **dónde van el stop loss y el take profit** en ATRs (o el take profit en la banda media de Bollinger). Esos niveles los calcula el mismo código en el agente ([M6](M06-AI-AGENT.md)) y en el backtest, así que el backtest mide exactamente lo que opera el agente
- Gestiona **datasets** de backtesting (rango de velas + features para un símbolo y timeframe)

## Páginas

Hash routing: la URL real es `/#/<ruta>`.

**Páginas — Usuario (cualquier usuario autenticado):**
- `/#/strategies` — "Estrategias" (Explorar): lista con tipo, régimen, **Dirección** ("Compra" o badge "Venta en corto", desde 2026-12-09), timeframe y cantidad de reglas. El detalle muestra la dirección (en corto: "Solo en perpetuos, a 1x."). Click en la fila abre un panel lateral con el detalle completo. El super admin ve además "Nueva estrategia" y "Editar" (diálogo con editor de reglas JSON y validación de coherencia en vivo); el socio y el inversor la ven en solo lectura (`useCanManage()`).

- `/#/backtest` — "Backtesting" (Explorar): estrategia, símbolo, timeframe, historia (500–3000 velas) y capital; resultado contra comprar y mantener, % de ganadoras, R/R real, profit factor, caída máxima y operaciones simuladas. Se abre también con "Probar en el pasado" en el detalle de una estrategia (`?strategy_id=`). Desde el 2026-12-09 la tabla de operaciones tiene la columna **Lado** (Largo / Corto), el resumen dice "Opera en compra" u "Opera en corto" y cuántas señales no se abrieron por no tener stop loss y take profit válidos o un riesgo/beneficio bajo el mínimo.

**Páginas — Administrador:** ninguna propia; crear y editar se hace en `/#/strategies` (desde 2026-10-23).

## Entregables

Tablas: `strategies`, `datasets`

Entregables:
- ✅ CRUD estrategias con config JSON (reglas, régimen requerido, timeframe, risk_pct)
- ✅ Tipos soportados: trend_following, mean_reversion
- ✅ Validación coherencia tipo/régimen (hint en vivo en UI + validación backend)
- ✅ Web UI: `/#/strategies` (consulta para todos + crear/editar para el super admin) — en React desde 2026-10-08; una sola página desde 2026-10-23
- ✅ API: GET/POST `/api/strategies`, GET/PUT `/api/strategies/{id}`
- ✅ Seed: 12 estrategias de ejemplo (`database/seeds/strategies.py`; 9 hasta el 2026-12-08)
- ✅ (2026-10-20) Tests unitarios: estrategias (crear/editar/ver/listar, coherencia tipo↔régimen), datasets y evaluación de reglas
- ✅ (2026-10-20) **Backtesting sin IA**: `domain/backtest.py` (`run_backtest`), `RunBacktestService`, `POST /api/backtests`, página Backtesting; reglas evaluadas con `domain/rule_evaluation.py` (la misma función que usa la IA)
- ✅ (2026-10-20) Tests: `tests/strategies/test_backtest.py` (motor, servicio con indicadores reales en memoria, historia paginada)
- ✅ (2026-12-09) **Dirección y niveles:** `parameters.direction` (`long` | `short`), `sl_atr` / `tp_atr` / `tp_target`; validación `STRATEGY_INVALID_DIRECTION` y `STRATEGY_INVALID_LEVELS` (422) al crear y editar; módulo puro `domain/trade_levels.py` (`compute_levels`, `level_feature_keys`) compartido con el agente
- ✅ (2026-12-09) **Backtest en corto** (solo perpetuos, `BACKTEST_SHORT_NEEDS_PERPETUAL`), mismos niveles que el agente, R/R mínimo `AGENT_MIN_RR_RATIO` (`skipped_levels`) y lado por operación; columna Lado y dirección en la página
- ✅ (2026-12-09) Seed: EMA Trend Follower 3.0.0, Bearish EMA Follower 2.0.0 (corto) y Bollinger Band Reversion 1.2.0

## Decisiones de diseño

| Decisión | Motivo | Alternativa descartada |
|---|---|---|
| Toda la configuración en `strategies.parameters` (JSON): `strategy_type`, `regime_required`, `timeframe_code`, `rules`, `risk_pct` | Nuevas estrategias sin migraciones; el agente lee el JSON tal cual | Una columna por parámetro |
| Dos tipos: `trend_following` y `mean_reversion`, cada uno ligado a un régimen válido | Evita configuraciones incoherentes (seguir tendencia en un rango lateral) | Tipos libres sin validar |
| Validación tipo↔régimen en backend (`STRATEGY_INCOHERENT_REGIME`, 422) **y** hint en vivo en la UI | La UI guía, el backend garantiza | Solo validación en el frontend |
| Reglas como `{indicator, operator, value}`; `value` puede ser un número **o el nombre de otro indicador** (`ema_20 > ema_50`); operadores `lt`, `gt`, `lte`, `gte`, `eq` | Lenguaje de reglas declarativo y evaluable de forma determinista por [M6](M06-AI-AGENT.md); una regla inválida o sin dato **falla** (fail-closed) | Código Python por estrategia |
| `risk_pct` vive en la estrategia | El tamaño de posición de [M6](M06-AI-AGENT.md) (`Capital × risk_pct / \|entry − SL\|`) queda versionado con la estrategia | Riesgo global fijo |
| `(name, version)` único (`STRATEGY_DUPLICATE_NAME_VERSION`) | Versionar estrategias sin pisar las anteriores | Editar en sitio sin versión |
| Prefijo API `/api/strategies` | Originalmente para no colisionar con la página Jinja `/strategies`; desde 2026-10-08 todas las rutas REST viven bajo `/api` (`settings.API_PREFIX`) y la UI usa hash routing (`/#/strategies`), así que la colisión ya no existe | Cambiar la ruta de la página |
| Lectura para cualquier usuario autenticado, escritura solo admin | El trader ve las estrategias disponibles pero no las altera | Estrategias por usuario |
| Seed de estrategias con `get_or_create` por (name, version); una corrección es una **versión nueva** | Arranque rápido e idempotente; no cambia estrategias que ya usan agentes | Crearlas a mano / actualizar la fila existente |
| `description` limitada a **2000 caracteres** en `CreateStrategyRequest` y `UpdateStrategyRequest` (además `name` 1–120 y `version` ≤ 32) | Acota la entrada del usuario (se guarda en la BD y se muestra en la UI): evita textos enormes | Sin límite |
| **Backtest sin IA**: reglas + régimen como la IA, entrada en la apertura siguiente, niveles de la estrategia (`trade_levels`, 1,5 / 3 ATR por defecto), riesgo de la estrategia con tope 1 %, comisión por lado; SL gana si se tocan los dos; largos y, en perpetuos, cortos (desde 2026-12-09; antes solo largos) | Mide si las reglas tienen ventaja de forma gratis, rápida y repetible; sin mirar el futuro | Llamar al LLM en cada vela (costoso, lento y no repetible) |
| **Niveles en un módulo puro compartido** (`domain/trade_levels.py`, 2026-12-09): largo SL = entrada − `sl_atr`·ATR, TP = entrada + `tp_atr`·ATR; corto, el espejo; `tp_target: "bb_mid"` → TP en la banda media de Bollinger (sin operación si queda del lado equivocado); por defecto 1,5 / 3 ATR (2:1). `level_feature_keys` = `{atr_14}` (+ `bb_mid`) | Antes la IA inventaba entrada/SL/TP y el backtest usaba 1,5/3 ATR: el backtest no medía lo que operaba el agente. Con una sola función, los dos usan los mismos niveles | Dejar que el LLM proponga los niveles (esquema anterior) · copiar la fórmula en cada lado |
| **Dirección** `parameters.direction` = `long` \| `short`; sin declarar, `short` si el régimen es `trend_down` y `long` en otro caso. Un `long` no puede pedir `trend_down` ni un `short` `trend_up` (`is_valid_direction`, `STRATEGY_INVALID_DIRECTION`) | Las estrategias viejas de tendencia bajista pasan a ser cortos sin migrar el JSON; comprar en tendencia bajista o vender en corto en alcista no tiene sentido | Campo obligatorio (rompía las estrategias existentes) |
| `sl_atr` / `tp_atr` > 0 si vienen y `tp_target` ∈ {`atr`, `bb_mid`} (`has_valid_levels`, `STRATEGY_INVALID_LEVELS`) | Un nivel cero o negativo daría un stop en la entrada y una posición infinita | Validar solo al operar |
| El backtest **salta** las señales sin niveles válidos o con R/R < `AGENT_MIN_RR_RATIO` (`skipped_levels`) | El agente las rechazaría (`LEVELS_UNAVAILABLE` / `RR_RATIO_TOO_LOW`); contarlas inflaría el resultado. Importa sobre todo con `tp_target: bb_mid`, donde el R/R depende de la banda | Abrirlas igual |
| **Estrategias corregidas como versiones nuevas** (2026-12-09): EMA Trend Follower 3.0.0, Bearish EMA Follower 2.0.0, Bollinger Band Reversion 1.2.0, con `atr_pct` y `dist_ema20_atr` ([M3](M03-FEATURE-ENGINEERING.md)) | Entran en el retroceso a la EMA20 en vez de cuando "todo ya subió", filtran volatilidad mínima para que la comisión no se coma el recorrido y sirven para cualquier activo. Las versiones viejas quedan para los agentes que ya las usan | Editar las versiones existentes (cambiaría agentes en marcha) |
| **Evaluación de reglas única** (`domain/rule_evaluation.py`) para la IA y el backtest | Si cada uno evaluara a su manera, el backtest no mediría lo mismo que opera el agente | Copia del código en el backtest |
| Métricas del backtest con `orders/domain/performance.py` (`compute_performance`) | Se comparan en la misma escala con la pestaña Rendimiento de los agentes reales | Métricas propias del backtest |

## Avance

| Métrica | Valor | Evidencia |
|---|---|---|
| Alcance original | **100 %** (7/7) | CRUD, tipos, validación, UI, API, seed y tests unitarios completos |
| Madurez | **≈ 78 %** | Funcionalidad 90 · Tests 80 · Seguridad 80 · Operación 60 |

- **Funcionalidad (90):** backtesting sin IA (`POST /api/backtests`, página `/#/backtest`), en largo y en corto con los mismos niveles que el agente (2026-12-09); `datasets` sigue siendo solo un registro de metadatos sin UI. La dirección y los niveles no tienen campos en el formulario (solo JSON por API o seed). **Sin evidencia de edge todavía:** el backtest local del 2026-12-09 (pocas velas, mercado en caída) dio positiva solo la estrategia en corto en BTC, UNI y oro (19 operaciones en total, profit factor 1,2–4,1); los largos perdieron poco o no operaron. No es estadísticamente significativo.
- **Tests (80):** ~100 tests en `tests/strategies/` (servicios, entidad, reglas, backtest; `test_backtest.py` con cortos desde 2026-12-09). Faltan las rutas (TestClient), los repositorios con BD y tests propios de `trade_levels.py` y de `STRATEGY_INVALID_DIRECTION` / `STRATEGY_INVALID_LEVELS`.
- **Operación (60):** hay seed, pero no existe forma de comparar el rendimiento real de cada estrategia.

## Posibles mejoras

| Prioridad | Mejora | Esfuerzo |
|---|---|---|
| Alta | **Validar el edge de las estrategias nuevas** (2026-12-09) con backtests de 1000+ velas en 1h y 4h sobre `BTC/USDT:USDT`, `ETH/USDT:USDT`, `SOL/USDT:USDT` y oro, antes de crear agentes con ellas; anotar los resultados aquí | S |
| Alta | Tests de `trade_levels.py` (largo, corto, `bb_mid` del lado equivocado, ATR nulo, precios ≤ 0) y de las validaciones de dirección y niveles | S |
| Media | Campos **Dirección**, **SL en ATRs**, **TP en ATRs** y **TP en la banda media** en el formulario de estrategias (hoy solo por API o seed; editar conserva los que ya tenga) | S |
| Media | Backtesting sobre `datasets` (hoy usa la historia del exchange) | M |
| Media | Validar `rules` al guardar: indicadores existentes en el feature set, operador válido y `value` numérico o indicador conocido (hoy una regla mal escrita simplemente "falla" en [M6](M06-AI-AGENT.md)) | S |
| Media | Métricas por estrategia (señales aprobadas/rechazadas, Win Rate real) leyendo `signals` → `orders` → `fills` | M |
| Media | UI de `datasets` (la API existe, la UI no) | S |
| Baja | Nuevos tipos de estrategia (breakout, momentum) y plantillas clonables desde la UI | M |
| Baja | Archivar/deprecar estrategias en lugar de borrarlas | S |

## Fuera de alcance y pendientes conocidos

- Optimización de parámetros (barrido de `sl_atr`, `tp_atr`, umbrales de reglas).
- Estrategias propias por usuario (hoy solo el admin las gestiona).

## Detalle técnico

### Backtesting (2026-10-20)
- `POST /api/backtests` (token, rate limit 3/min por usuario, `backtest_rate_limiter`): `{strategy_id, symbol_id, timeframe_id, bars (300–3000), initial_capital?, fee_pct? (≤ 0.01)}`. No guarda nada.
- `RunBacktestService` → `FetchCandleHistoryService` ([M2](M02-MARKET-DATA.md), `bars + 250` velas de calentamiento) → `compute_feature_rows` ([M3](M03-FEATURE-ENGINEERING.md)) → `run_backtest` → `compute_performance` ([M8](M08-ORDERS-EXECUTION.md)).
- Desde el 2026-12-09: `RunBacktestService` recibe `symbol_repo`; una estrategia en corto sobre un símbolo spot → `BACKTEST_SHORT_NEEDS_PERPETUAL` (422). `BacktestConfig` toma de la estrategia `sl_atr`, `tp_atr`, `tp_target` y suma `min_rr` (= `AGENT_MIN_RR_RATIO`) y `allow_short` (= el símbolo es perpetuo). `run_backtest(series, rules, regime_required, config, direction)`; `_open` usa `compute_levels` con la apertura de la vela siguiente como entrada y devuelve `None` (→ `skipped_levels`) si no hay niveles o el R/R no llega. `BacktestTrade.side`; salida y P&L en espejo para cortos (SL arriba, TP abajo, hueco de precio en la apertura). Las operaciones se pasan a `compute_performance` como venta + recompra en un corto.
- Respuesta: además de lo anterior, `direction`, `skipped_levels`, `tp_target` (`atr` si no se declara), `min_rr` y `side` en cada operación de `closed_trades`.
- Códigos: `STRATEGY_NOT_FOUND`, `SYMBOL_NOT_FOUND`, `BACKTEST_STRATEGY_WITHOUT_RULES`, `BACKTEST_NOT_ENOUGH_HISTORY`, `BACKTEST_SHORT_NEEDS_PERPETUAL` y los de ccxt (`rest/backtests/error_messages.py`).
- Front: `strategies/pages/backtest.tsx`, `runBacktest` / `useRunBacktestMutation`; ruta `routes/_app/backtest.tsx` (`validateSearch`: `strategy_id`).

### Tablas en BD
| Tabla | Acción | Nota |
|-------|--------|------|
| `strategies` | WRITE | CRUD completo, parameters JSON |
| `datasets` | WRITE | CRUD básico (sin UI aún) |

### Modelos ORM (`app/modules/strategies/infrastructure/`)
| Archivo | Clase | Tabla |
|---------|-------|-------|
| `strategy_model.py` | `StrategyModel` | `strategies` |
| `dataset_model.py` | `DatasetModel` | `datasets` |

### Repositorios
| Domain | Infrastructure |
|--------|----------------|
| `domain/strategy_repository.py` | `infrastructure/strategy_repository_impl.py` |
| `domain/dataset_repository.py` | `infrastructure/dataset_repository_impl.py` |

### Servicios (`app/modules/strategies/services/`)
| Subdir | Servicios |
|--------|-----------|
| `strategies/` | `list_strategies_service.py`, `create_strategy_service.py`, `update_strategy_service.py` |
| `datasets/` | `list_datasets_service.py`, `create_dataset_service.py` |

Provider: `app/modules/strategies/providers/strategy_provider.py` → `StrategyServiceFactory`

### Endpoints REST
| Método | Ruta | Auth | Nota |
|--------|------|------|------|
| GET | `/api/strategies` | token | Lista todas las estrategias |
| POST | `/api/strategies` | admin | Crea estrategia |
| GET | `/api/strategies/{id}` | token | Detalle estrategia |
| PUT | `/api/strategies/{id}` | admin | Actualiza estrategia |
| GET | `/api/datasets` | token | Lista datasets |
| POST | `/api/datasets` | admin | Crea dataset |

Schemas (`rest/strategies/schemas.py`): `name` 1–120, `version` ≤ 32 (por defecto `1.0.0`), `description` ≤ 2000 (crear y editar), `parameters` obligatorio al crear. Una descripción más larga → 422 de validación.

El router declara `prefix="/strategies"` / `"/datasets"` (sin `/api`); el `/api` lo añade `app_factory.py` con `settings.API_PREFIX`.

Routers registrados en `app/app_factory.py` (dentro de `api_routers`):
```python
from app.modules.strategies.rest import strategies_router, datasets_router
```

### Frontend (`frontend/src/modules/strategies/`)
| Ruta | Archivo de ruta | Página / componentes |
|-----|----------|----|
| `/#/strategies` | `routes/_app/strategies.lazy.tsx` | `pages/strategies.tsx` (`StrategiesPage`) + `components/strategies-table.tsx` + `components/strategy-detail-sheet.tsx` + `components/strategy-form-dialog.tsx` (solo super admin; reglas en `Textarea` JSON validado con zod; aviso de incoherencia tipo↔régimen en vivo) |

- API: `api/strategies.api.ts`; hooks `use-strategies-queries.ts` (`useStrategiesQuery`, también en dashboard, agent y bots) y `use-strategies-mutations.ts`; etiquetas `lib/strategies-labels.ts`; `components/strategy-regime-badge.tsx`.
- `datasets` sigue sin UI.
- Dirección (2026-12-09): `lib/strategies-labels.ts` → `STRATEGY_DIRECTION_LABELS` (Compra / Venta en corto) y `strategyDirection(parameters)` (misma regla que el backend: sin declarar, corto si `trend_down`); columna **Dirección** en `strategies-table.tsx`, fila en `strategy-detail-sheet.tsx`, badge "Venta en corto · perpetuos" en el paso 2 del asistente de agentes ([M7](M07-BOTS-SIGNALS.md)); `StrategyParameters` tipa `direction`, `sl_atr`, `tp_atr`, `tp_target`. `pages/backtest.tsx`: columna **Lado**, `skipped_levels` y dirección en el resumen.

### Estructura del JSON parameters (strategies.parameters)
```json
{
  "strategy_type": "trend_following | mean_reversion",
  "regime_required": "trend_up | trend_down | sideways | null",
  "timeframe_code": "1h | 4h | ...",
  "rules": [{"indicator": "rsi_14", "operator": "lt", "value": 30}],
  "risk_pct": 0.01,
  "direction": "long | short",        // opcional; sin declarar: short si trend_down
  "sl_atr": 1.5,                      // opcional; SL a N ATRs de la entrada
  "tp_atr": 3,                        // opcional; TP a N ATRs (si tp_target = atr)
  "tp_target": "atr | bb_mid"         // opcional; bb_mid = TP en la banda media
}
```

### Validación coherencia tipo↔régimen
- `trend_following` solo es válido con `trend_up` o `trend_down`
- `mean_reversion` solo es válido con `sideways`
- Hint en vivo en UI + validación en backend (`STRATEGY_INCOHERENT_REGIME`, 422)

### Dirección y niveles (`Strategy`, `domain/trade_levels.py`, 2026-12-09)
- `Strategy.direction` (declarada o deducida del régimen), `is_short`, `is_valid_direction()`, `has_valid_levels()`; `VALID_DIRECTIONS = ("long", "short")`, `VALID_TP_TARGETS = ("atr", "bb_mid")`. `CreateStrategyService` y `UpdateStrategyService` → `STRATEGY_INVALID_DIRECTION` / `STRATEGY_INVALID_LEVELS` (422).
- `compute_levels(direction, entry, features, params) -> TradeLevels | None` (`entry`, `stop_loss`, `take_profit`, `risk_per_unit`, `reward_per_unit`, `rr_ratio`); `None` sin ATR positivo, con precios ≤ 0 o con `bb_mid` del lado de la pérdida. El filtro del R/R mínimo lo aplica quien llama.
- `level_feature_keys(params)`: `{"atr_14"}` y `"bb_mid"` si `tp_target = bb_mid`. El agente ([M6](M06-AI-AGENT.md)) y la creación de agentes ([M7](M07-BOTS-SIGNALS.md)) exigen que el conjunto de indicadores los calcule.

### Seed
- `database/seeds/strategies.py` — 12 estrategias de ejemplo, idempotente por (name, version) (en una BD existente: `uv run python -m database.seeds strategies` para sumar las nuevas):
  - EMA Trend Follower 1.0.0 (1h) y 2.0.0 (4h), Bearish EMA Follower 1.0.0, MACD Crossover 1.0.0
  - RSI Mean Reversion 1.0.0 y Bollinger Band Reversion 1.0.0 (versiones viejas con reglas defectuosas: `bb_lower > 0` siempre se cumple; la segunda no usa bandas)
  - RSI Mean Reversion **1.1.0** (`bb_bandwidth < 3`) y Bollinger Band Reversion **1.1.0** (`1 < bb_bandwidth < 5`): las corrigen; solo las acepta el conjunto Rango o Completo
  - **Tendencia Metales 1.0.0** (trend_up, 4h, 1 %): EMAs alineadas, RSI 50–70, `macd_hist > 0`; sin `vol_rel` ni `atr_14` absoluto, para que sirva en oro, plata y demás perpetuos TradFi
- **Versiones del 2026-12-09** (12 estrategias en total; las anteriores no se tocan):
  - **EMA Trend Follower 3.0.0** (largo, `trend_up`, 4h, 1 %, SL 1,5 / TP 3 ATR): retroceso a la EMA20 — `ema_20 > ema_50`, `40 < rsi_14 < 60`, `−0,5 < dist_ema20_atr < 1`, `atr_pct > 0,5`.
  - **Bearish EMA Follower 2.0.0** (**corto**, `trend_down`, 4h, 1 %, SL 1,5 / TP 3 ATR, solo perpetuos): el espejo, rebote a la EMA20 — `ema_20 < ema_50`, `40 < rsi_14 < 60`, `−1 < dist_ema20_atr < 0,5`, `atr_pct > 0,5`.
  - **Bollinger Band Reversion 1.2.0** (largo, `sideways`, 1h, 0,8 %, SL 1 ATR, TP en la banda media): `rsi_14 < 32`, `vol_rel < 2`, `atr_pct > 0,4`; solo opera si la banda media queda a ≥ 2 veces la distancia del stop.
- `bb_bandwidth` está en % del precio medio (pandas-ta BBB) y es comparable entre activos; `atr_14` está en unidades de precio y no (la regla `atr_14 > 0.005` de EMA Trend Follower 2.0.0 casi siempre se cumple). Por eso las versiones nuevas usan `atr_pct`.

## Gotchas críticos

- ~~Prefijo `/api/` obligatorio por colisión con la página web~~ — resuelto el 2026-10-08: ya no hay router web; todas las rutas REST van bajo `/api`.
- `build_list_response` retorna `{"data": [...array...]}`, no `{"data": {"items": [...]}}`. El front tipa `api.get<Strategy[]>('/strategies')` directamente sobre el array.
- `errorCode` en una respuesta exitosa es 200/201, **nunca 0**: el api-client del front detecta errores con `errorCode >= 400`.
- **Duplicado nombre+versión con espacios** (corregido el 2026-10-20): `CreateStrategyService` comprobaba el duplicado con el nombre tal cual llegaba y guardaba el nombre recortado, así que `" EMA Trend Follower"` pasaba el control y chocaba con el UNIQUE `(name, version)` de la BD (500 en lugar de 409). Ahora recorta antes de comprobar.
- Pendiente: un nombre de solo espacios pasa el schema (`min_length=1`) y se guarda vacío tras el recorte; una descripción de solo espacios se guarda como `""` (no como `None`).
- El texto original hablaba de "warning" para la incoherencia tipo↔régimen; el código actual **rechaza** con `STRATEGY_INCOHERENT_REGIME` (HTTP 422).
- **Estrategias viejas de tendencia bajista son cortos (2026-12-09):** sin `direction`, una estrategia `trend_down` (p. ej. Bearish EMA Follower 1.0.0) se trata como corto. Síntoma: un agente sobre un símbolo spot con ella falla con `AGENT_SHORT_NEEDS_PERPETUAL` → causa: el corto solo existe en perpetuos → solución: usar un perpetuo (`BTC/USDT:USDT`) o una estrategia de compra. Lo mismo al crear desde la UI una estrategia `trend_down`: queda en corto.
- **Entrada del backtest ≠ entrada del agente:** el backtest entra en la **apertura de la vela siguiente**; el agente toma como entrada el **último cierre** (y al aprobar se revalida al precio actual, [M8](M08-ORDERS-EXECUTION.md)). Los niveles se calculan igual, pero sobre precios un poco distintos.
- **`tp_target: bb_mid` y R/R:** si la banda media está cerca, el R/R no llega al mínimo y la operación se salta (backtest) o se rechaza con `RR_RATIO_TOO_LOW` (agente). Es esperado: muchas señales de Bollinger Band Reversion 1.2.0 no se abren.

## Tests

Unitarios sin BD ni red (repositorios `MagicMock`). Correr: `uv run python -m pytest tests/strategies -q`.

| Archivo | Tests | Qué cubre |
|---|---:|---|
| `tests/strategies/test_strategy_services.py` | 44 | Coherencia tipo↔régimen (tabla completa, régimen nulo o desconocido), tipos válidos, accesos a `parameters`; crear (recorte de textos, 409 por duplicado también con espacios, 422 por tipo o régimen), editar (404, 409 contra otra estrategia pero no contra sí misma, revalidación de `parameters`), ver y listar; commit solo en éxito; textos de `error_messages.py` (estrategias y backtesting) |
| `tests/strategies/test_dataset_services.py` | 7 | Crear dataset (fin ≤ inicio → `DATASET_INVALID_DATE_RANGE` 422, rangos abiertos, recorte), ver (404) y listar |
| `tests/strategies/test_rule_evaluation.py` | 30 | `evaluate_rule` / `rules_pass` (la misma función de la IA y el backtest): cada operador con números concretos, tolerancia de `eq` (< 0,0001), indicador contra indicador, umbral en texto numérico, fail-closed (indicador u operador inexistente, dato nulo, NaN, umbral raro), una regla rota bloquea la entrada |
| `tests/strategies/test_backtest.py` | 21 | Motor de backtest, `RunBacktestService` con indicadores reales y tope del 1 %, historia paginada (2 casos); desde 2026-12-09: corto en perpetuo que sale por TP abajo y por SL arriba, estrategia en corto que nunca abre en spot, TP en banda media con R/R bajo → saltada, `BACKTEST_SHORT_NEEDS_PERPETUAL` |

`FetchCandleHistoryService` (de [M2](M02-MARKET-DATA.md)) tiene además 15 tests en `tests/market/test_fetch_candle_history_service.py`.

**Sin cubrir:** rutas REST (TestClient, incluido el rate limit de `/api/backtests`), los repositorios contra MySQL, `trade_levels.py` por separado y `STRATEGY_INVALID_DIRECTION` / `STRATEGY_INVALID_LEVELS`.

## Riesgos

- Una regla mal escrita (indicador inexistente, operador no soportado) **hace fallar siempre** la estrategia en [M6](M06-AI-AGENT.md) sin avisar al editarla.
- El backtest existe, pero **todavía no hay evidencia de edge**: los resultados del 2026-12-09 son de muestras chicas en un solo tipo de mercado (ver la nota de edge en [`_ROOT.md`](_ROOT.md)).

## Historial

- **2026-03** — Módulo completado: CRUD estrategias/datasets, validación de coherencia, UI `/strategies` y `/admin/strategies`, seed de 6 estrategias.
- **2026-03** — Fix de colisión de rutas: el API pasa a `/api/strategies`.
- **2026-10-08** — API headless (/api), páginas migradas a React (frontend/).
- **2026-10-10** — Seed: RSI Mean Reversion 1.1.0 y Bollinger Band Reversion 1.1.0 (reglas de bandas corregidas) y Tendencia Metales 1.0.0 para perpetuos TradFi.
- **2026-10-19** — Auditoría de seguridad (límites de entrada): `description` de la estrategia ≤ 2000 caracteres al crear y al editar.
- **2026-10-20** — "Gestionar estrategias" pasa del grupo admin Supervisión a **Configuración**.
- **2026-10-20** — Backtesting sin IA (motor puro, `POST /api/backtests`, página Backtesting, "Probar en el pasado") y evaluación de reglas compartida con la IA.
- **2026-10-20** — Tests unitarios de estrategias, datasets y evaluación de reglas (81 nuevos en `tests/strategies/`). Destaparon un bug, corregido: crear una estrategia con espacios alrededor de un nombre+versión existente daba 500 (IntegrityError) en lugar de 409.
- **2026-10-23** — Se fusionan las dos páginas: "Gestionar estrategias" (`/admin/strategies`, Configuración) desaparece y crear/editar pasa a "Estrategias" de Explorar, visible solo para el super admin.
- **2026-12-09** — **Dirección y niveles compartidos:** `parameters.direction` (largo / corto, deducida del régimen si falta), `sl_atr` / `tp_atr` / `tp_target` con `STRATEGY_INVALID_DIRECTION` y `STRATEGY_INVALID_LEVELS`; `domain/trade_levels.py` lo usan el agente ([M6](M06-AI-AGENT.md)) y el backtest. Backtest en corto solo en perpetuos (`BACKTEST_SHORT_NEEDS_PERPETUAL`), R/R mínimo y `skipped_levels`, lado por operación. Seed: EMA Trend Follower 3.0.0, Bearish EMA Follower 2.0.0 (corto) y Bollinger Band Reversion 1.2.0 (12 estrategias). Front: columna y detalle de Dirección, columna Lado en Backtesting. Backtest local sobre velas de la BD (muestra chica, mercado en caída): solo la estrategia en corto dio positiva en BTC, UNI y oro (19 operaciones, PF 1,2–4,1); falta validar con 1000+ velas.
