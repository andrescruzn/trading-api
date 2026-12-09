# Módulo 7 — Bots & Signals (Agentes y Señales) ✅ COMPLETO

← [Índice de módulos](_ROOT.md)

## Ficha

| Campo | Valor |
|---|---|
| Estado | ✅ Completo |
| Avance (alcance original) | 100 % — 11/11 entregables (+ 6 del modo de ejecución, 2026-10-19; + 1 de señales compartidas, 2026-10-20; + 1 de agentes reales y demo, 2026-10-26; + 1 del historial del agente, 2026-10-27; + 1 de agentes sandbox, 2026-12-01) |
| Madurez (estimada) | 81 % — ver [Avance](#avance) |
| Tablas | `bots`, `signals`, `signal_subscriptions`, `audit_logs` (R/W; historial del agente); `users` (R: `telegram_chat_id` y nombre de quien actuó); `strategies`, `accounts`, `account_balances`, `candles`, `candle_features`, `feature_sets`, `symbols`, `timeframes` (R) |
| Depende de | [M2](M02-MARKET-DATA.md), [M3](M03-FEATURE-ENGINEERING.md), [M4](M04-ACCOUNTS-PORTFOLIO.md), [M5](M05-STRATEGIES.md), [M6](M06-AI-AGENT.md); [M9](M09-ALERTS.md) (aviso por Telegram de señales pendientes y de señales compartidas) |
| Lo usan | [M8](M08-ORDERS-EXECUTION.md) (órdenes por bot, ejecución de señales), [M9](M09-ALERTS.md) (hooks de señal/error), [M11](M11-FUND.md) (capital del agente del fondo vía `FundCapitalPort`), scheduler de [M2](M02-MARKET-DATA.md) (señales automáticas), dashboard de [M1](M01-AUTH.md) |
| Prefijo API | `/api/bots`, `/api/signals` (ver [corrección de rutas](#corrección-de-rutas)) |
| Frontend | `frontend/src/modules/bots` |
| Última revisión | 2026-12-09 (página propia de agentes reales `/live-agents`; antes: acción de la señal según la dirección de la estrategia, venta en corto en perpetuos) |

## Descripción

**En palabras simples:** Es el piloto automático y el **punto de entrada de la app**. En la interfaz los bots se llaman **agentes**: un agente vigila un símbolo, aplica una estrategia y le pide a la IA que confirme cada operación. Cada agente tiene un **modo de ejecución** que decide qué pasa cuando la IA aprueba: **Manual** (tú decides todo), **Con aprobación** (te pide confirmación en la app o en Telegram) o **Automático** (envía la orden solo).

**Qué hace:**
- **Tres tipos de agente que conviven (demo desde 2026-10-26, sandbox desde 2026-12-01):** **reales** (`mode = live`), que operan la billetera única de Binance con el capital que les da el fondo ([M11](M11-FUND.md)) y se ven en **Agentes reales**; **sandbox** (`mode = sandbox`), cuyas órdenes van de verdad a la **testnet de Binance** con saldo ficticio y un monto propio escrito al crearlos (no entran al fondo), y se ven en **Agentes sandbox**; y **demo** (`mode = paper`), con dinero simulado: al crearlos solo se escribe el **monto**, no llegan a Binance ni tocan la billetera o el fondo, y se ven en **Agentes demo**. No hay variable de entorno que apague los reales ni que mande todo a la testnet (`LIVE_USE_SANDBOX` se quitó el 2026-12-01).
- Crea **agentes** (tabla `bots`) con nombre + tipo (real o demo) + símbolo + estrategia + conjunto de indicadores + parámetros de riesgo + modo de ejecución. El cliente no elige cuenta: un real queda sobre la cuenta de la billetera de Binance y un demo sobre una cuenta de práctica interna nueva ("Demo · <nombre>") con el monto como balance inicial.
- Valida al crear: que existan las referencias, el monto del demo o sandbox (> 0 y ≤ 1.000.000.000; prohibido en un real), que el conjunto de indicadores cubra las reglas de la estrategia **y lo que necesitan el SL/TP** (`atr_14`, y `bb_mid` si el TP es la banda media; desde 2026-12-09), que una estrategia **en corto** vaya sobre un **perpetuo** (`BOT_SHORT_NEEDS_PERPETUAL`), la regla del 1 % y las reglas del modo de ejecución. Un **real** exige además la billetera de Binance lista: llaves en el `.env` y una sincronización que no las rechazó (ver Gotchas); la misma revisión se hace al iniciarlo o reanudarlo. Un **sandbox** exige las claves de testnet en el `.env` (`BINANCE_TESTNET_API_KEY` / `_SECRET`) al crearlo e iniciarlo (`BOT_SANDBOX_NOT_CONFIGURED`). El tipo no se cambia después.
- Los agentes se activan (`start`), pausan (`pause`) y detienen (`stop`) con una máquina de estados.
- Un usuario solo ve y opera **sus** agentes (propiedad por cuenta); el admin ve todos.
- **Manual:** la señal se genera con "Analizar ahora" y la orden la crea la persona.
- **Con aprobación / Automático:** el scheduler genera una señal por **vela cerrada**. Si la IA aprueba una BUY/SELL, la señal queda **pendiente** hasta su vencimiento (`expires_at`): en Con aprobación se avisa por Telegram (y correo) —"Compra por aprobar" o "Venta en corto por aprobar"— y se aprueba o descarta desde la app o Telegram; en Automático se ejecuta en el acto ([M8](M08-ORDERS-EXECUTION.md)).
- Señales APROBADAS: BUY o SELL + entry, SL, TP, position_size, rr_ratio. Desde el 2026-12-09 la acción sale de la **dirección de la estrategia** ([M5](M05-STRATEGIES.md)): largo → BUY (compra); corto → SELL que abre una **venta en corto** (solo perpetuos; en pantalla "Venta en corto"). RECHAZADAS: HOLD, `approved=False`; todas persisten.
- El agente le pasa a la IA **su** riesgo (`risk_params.risk_pct`, acotado al 1 %), no el de la estrategia.
- **Fondo común (2026-10-23, [M11](M11-FUND.md)):** si el agente está en el fondo, el 1 % se calcula sobre **su** capital (`FundCapitalPort`, `bots/domain/fund_capital_port.py`, inyectado en `GenerateSignalService` como `fund_capital`; `AnalyzeService.analyze(capital=…)`). Un agente sobre la billetera de la plataforma sin pool no genera señales (`AGENT_NO_FUND_CAPITAL`).
- `features_hash`: SHA-256 del contexto de mercado, fingerprint para auditoría.
- **Señales compartidas:** el dueño de un agente puede activar **Compartir señales**; cualquier otro usuario lo ve en Track record y lo sigue. Quien lo sigue recibe por Telegram sus BUY/SELL aprobadas (acción, símbolo, timeframe, entrada, SL, TP, R/R), sin datos de la cuenta ni del dueño y sin botones: no ejecuta nada.
- Cada señal guarda qué servicio de IA respondió (`llm_provider`), con qué modelo (`llm_model`) y cuánto tardó (`llm_latency_ms`), y su **decisión de ejecución** (estado, canal, quién, cuándo y por qué falló).

## Páginas

Hash routing: la URL real es `/#/<ruta>`.

**Páginas — Usuario (cualquier usuario autenticado):**
- `/#/live-agents` — **Agentes reales** (desde 2026-12-09; antes eran Inicio; menú General, todos los roles: el staff ve los de todos, el inversor solo los suyos): `GET /api/bots?mode=live`, aviso "Dinero real", tarjeta **Señales por aprobar** y **Crear agente real**. `AgentsBoard` (compartido con sandbox y demo): tarjetas con estado (punto que late si está activo), símbolo · timeframe, precio (último cierre, variación frente a la vela anterior y régimen), estrategia, última señal y botones Iniciar/Reanudar/Pausar. Filtro Todos / Activos / Detenidos. Sin agentes: bienvenida que explica qué es un agente. Inicio (`/#/dashboard`, [M1](M01-AUTH.md)) es ahora un resumen con una tarjeta por tipo que lleva a cada lista.
- `/#/sandbox-agents` — **Agentes sandbox** (desde 2026-12-01; menú General, super admin y socio; `StaffGuard`): misma lista con `?mode=sandbox`, aviso "Testnet de Binance", tarjeta **Saldo de prueba** (suma de los montos) y **Crear agente sandbox**.
- `/#/demo-agents` — **Agentes demo** (menú General, super admin y socio; `StaffGuard`): misma lista que Agentes reales con `?mode=paper`, aviso "Dinero simulado", tarjeta **Dinero simulado** (suma de los montos) y **Crear agente demo**.
- `/#/live-agents/new`, `/#/sandbox-agents/new`, `/#/demo-agents/new` — **Asistente de creación** (desde 2026-12-09 la ruta da el tipo; `/#/agents/new?mode=` redirige a la del tipo; título "Nuevo agente real" / "Nuevo agente sandbox" / "Nuevo agente demo") en 4 pasos: (1) qué operar (solo símbolos con velas automáticas), (2) cómo opera (estrategia + conjunto de indicadores compatible, con el recomendado preseleccionado; las estrategias en corto llevan el badge **"Venta en corto · perpetuos"**), (3) con qué dinero (`MoneyStep`, una rama por tipo: en real, "Billetera de Binance" —el dinero se asigna después en su pestaña **Fondo**— + aviso de dinero real y de Futuros si es perpetuo: "sin apalancamiento (1x), en compra o en venta en corto según la estrategia"; en sandbox, "Testnet de Binance" + **Monto con el que opera** + aviso de claves de Futuros si es perpetuo; en demo, "Dinero simulado" + **Monto con el que opera**; en los dos últimos con lo que arriesga cada operación al 1 %), (4) revisar: nombre sugerido editable, riesgo de la estrategia en solo lectura, **"Cuando la IA aprueba una operación"** (selector Manual / Con aprobación / Automático, Manual por defecto; aviso en rojo si es Automático con cuenta live), "Iniciarlo al crear".
- `/#/live-agents/:id`, `/#/sandbox-agents/:id`, `/#/demo-agents/:id` — **Detalle** (desde 2026-12-09 cada tipo bajo su ruta; si el id es de otro tipo, redirige a la correcta; `/#/agents/:id` solo busca el agente y redirige, para los mensajes de Telegram o correo enviados antes del cambio): nombre editable, badge del modo de ejecución, controles, **Analizar ahora** (genera una señal y abre su detalle), aviso "Preparando datos" hasta que hay indicadores, pestañas Señales (columna **Ejecución**) · Órdenes (con Nueva orden) · Posiciones (+ ejecuciones) · **Fondo** (desde 2026-12-01; solo agentes reales y staff: `AgentFundTab` con el `PoolPanel` de [M11](M11-FUND.md); `?tab=fund` la abre directo — capital, participantes, en cola, salidas en cola, liquidaciones, **Asignar dinero** y **Liquidar**; sin pool, **Abrir al fondo** o el motivo por el que no se puede. Un aviso **Sin dinero asignado** en la cabecera lleva a esta pestaña) · **Mercado** (gráfico del precio de cierre con líneas de Entrada, SL y TP de la posición abierta —recorrible con el cursor o las flechas—, velas e indicadores del símbolo y timeframe del agente, con selector de cantidad y botón **Actualizar datos**, que descarga velas y recalcula indicadores también con el agente detenido; si no hay datos dice si se están preparando o cómo conseguirlos) · **Historial** (desde 2026-10-27: fecha, quién —o «Sistema»— y qué pasó: creó, editó con antes → después, inició, reanudó, pausó, detuvo, o el sistema lo pasó a error por pérdida máxima o lo pausó al desactivarse la cuenta de su dueño; paginado en el servidor) · Configuración (tarjeta "Cuando la IA aprueba una operación" para cambiar el modo en cualquier estado —Automático pide confirmación—; en Con aprobación incluye **Minutos para aprobar**, 1–1440, vacío = valor por defecto del servidor; tarjeta **Compartir señales** con una casilla —en cualquier estado— que explica qué ven los demás y cuántas personas lo siguen; reglas e indicadores explicados). El detalle de una señal pendiente muestra **Aprobar** / **Descartar** con la cuenta atrás ("Vence en 45 min") y, en live, una confirmación extra.
- `/#/dashboard` ([M1](M01-AUTH.md)) y `/#/live-agents` — tarjeta **Señales por aprobar** (solo si hay alguna): agente, acción, precios, R/R y botones Aprobar/Descartar; se refresca cada 30 s.
- `/#/track-record` ([M8](M08-ORDERS-EXECUTION.md)) — sección **Agentes que comparten sus señales** (`SharedAgentsSection`): estrategia, símbolo · timeframe, modo, estado y cuántos lo siguen, con **Suscribirme** / **Dejar de seguir**; los propios muestran "Es tuyo". Sin Telegram conectado, un aviso y el botón **Conectar Telegram** abren el diálogo de vínculo (también está en el menú de usuario).
- `/#/agents`, `/#/bots` y `/#/agent` redirigen a `/#/live-agents`. Las rutas de cada tipo salen de `AGENT_ROUTES` (`lib/agent-routes.ts`: `list`, `new`, `detail`); ningún link escribe `/agents/…` a mano. La miga del detalle y del asistente es "Agentes reales" en los reales, "Agentes sandbox" en los sandbox y "Agentes demo" en los demo (`AGENT_LIST_CRUMBS` en `lib/bots-labels.ts`), y el sidebar marca esa misma sección (comparten `/#/agents/:id`: manda la raíz de la miga, ver `getDeclaredNavUrl` en `app-shell/components/nav-section.utils.ts`). El detalle y las tarjetas muestran **Dinero**: "Billetera de Binance", "Testnet de Binance · $X" o "Dinero simulado · $X". Badges: Real (rojo), Sandbox (borde), Demo (gris).

**Páginas — Administrador (solo admin):**

## Entregables

Tablas: `bots`, `signals`

Entregables:
- ✅ Bot = nombre + cuenta + símbolo + estrategia + feature_set + parámetros de riesgo
- ✅ CRUD bots (start/pause/stop) con máquina de estados en domain entity
- ✅ Cada bot tiene su propio `feature_set_id` (migración m07b)
- ✅ Señales: BUY / SELL / HOLD con entry, SL, TP, position_size, rr_ratio (migración m07a)
- ✅ Señales rechazadas persisten con approved=False (trazabilidad completa)
- ✅ features_hash: SHA-256 del snapshot de features para auditoría
- ✅ Web UI en React: lista de agentes (en el inicio), asistente, detalle y vista admin
- ✅ 55 tests unitarios pasando (bot entity, status transitions, signal generation)
- ✅ **Agentes con nombre** (`bots.name`, migración `m07 add name to bots`)
- ✅ **Propiedad** en todas las rutas de bots y señales (404 para bots ajenos)
- ✅ **Servicio, modelo y latencia de la IA** por señal (`signals.llm_provider`, `llm_model`, `llm_latency_ms`; migración `m07 signals llm provider model latency`), visibles en el detalle de la señal
- ✅ **Validaciones al crear** (referencias, cuenta propia y activa, modo = cuenta, compatibilidad estrategia/indicadores, regla del 1 %)
- ✅ (2026-10-19) **Modo de ejecución** por agente: `bots.execution_mode` (`manual` | `approval` | `auto`) + `approval_ttl_minutes`, reglas en `execution_mode_rules.py`
- ✅ (2026-10-19) **Decisión de ejecución** por señal (`decision_status`, `expires_at`, `decided_at`, `decided_by_user_id`, `decision_channel`, `decision_reason`) con transición atómica
- ✅ (2026-10-19) **Señales automáticas por vela cerrada** en el scheduler (`app/modules/scheduler/execution_cycle.py`), una por vela (`candle_ts` + UNIQUE)
- ✅ (2026-10-19) **Cola de pendientes** `GET /api/signals/pending` (`ListPendingSignalsService`)
- ✅ (2026-10-19) **Riesgo del agente** (`effective_risk_pct`, acotado al 1 %) en el análisis
- ✅ (2026-10-20) **Señales compartidas**: `bots.share_signals` + tabla `signal_subscriptions`, `GET /api/bots/shared`, `POST`/`DELETE /api/bots/{id}/subscription`, hook `notify_subscribers` → `SharedSignalNotifier` ([M9](M09-ALERTS.md)), tarjeta en Configuración y sección en Track record, 31 tests
- ✅ (2026-10-27) **Historial del agente** en `audit_logs`: `BOT_CREATED`, `BOT_UPDATED` (campo: antes → después) y `BOT_STATUS_CHANGED` (con `reason` cuando lo decide el sistema), con quién actuó y en el mismo commit que el cambio; `GET /api/bots/{id}/history` y pestaña Historial
- ✅ (2026-10-19) UI: selector de modo (asistente + Configuración), badges de modo y de decisión, Aprobar/Descartar en el detalle de la señal y tarjeta de pendientes en el dashboard
- ✅ (2026-12-09) **Señales en corto:** acción según `result.direction` (largo → buy, corto → sell), `Signal.is_short_entry()` y `compute_rr_ratio` en espejo, `BOT_SHORT_NEEDS_PERPETUAL` y compatibilidad con `level_feature_keys` al crear; UI "Venta en corto" (etiqueta, badge del asistente, motivo `LEVELS_UNAVAILABLE`) y avisos de Telegram/correo

## Decisiones de diseño

| Decisión | Motivo | Alternativa descartada |
|---|---|---|
| En la UI "bot" se llama **agente**; código, tablas y API siguen siendo `bot` | El usuario piensa en "agentes" que operan por él; renombrar el backend no aporta y rompe contratos | Renombrar tablas y endpoints |
| La página "Agente de IA" (análisis puntual sin bot) se integra en cada agente como **Analizar ahora** | Un solo concepto para el usuario; el análisis queda guardado como señal | Mantener dos páginas con nombres parecidos |
| Bot = nombre + cuenta + símbolo + estrategia + feature set + `risk_params` | Un bot es una configuración completa y reproducible | Bot ligado solo a la estrategia |
| El asistente deriva **timeframe** y **riesgo** de la estrategia y el **modo** de la cuenta | Menos campos y sin incoherencias (antes se podían elegir distintos) | Pedirlos de nuevo en el formulario |
| Solo se ofrecen conjuntos de indicadores **compatibles** con las reglas de la estrategia y con lo que piden sus niveles (`atr_14`, `bb_mid` si `tp_target = bb_mid`; desde 2026-12-09); el backend lo vuelve a validar | Una regla o un nivel sin su indicador se rechazaría siempre en silencio | Dejar elegir cualquiera |
| **Estrategia en corto solo sobre un perpetuo** (`BOT_SHORT_NEEDS_PERPETUAL`, 422, en `CreateBotService`; 2026-12-09) | En spot no se vende lo que no se tiene; fallar al crear es mejor que un agente que rechaza cada análisis | Dejar crearlo y fallar en cada señal |
| Un bot ajeno responde **404** (`BOT_NOT_FOUND`) | No revela qué IDs existen | 403 |
| `GET /api/bots` sin `account_id` devuelve los bots del usuario; `?mine=true` hace lo mismo para admin | Una sola petición desde el front (antes una por cuenta) | `useBotsByAccountsQuery` con N peticiones |
| `risk_pct` ≤ 0.01 validado en el backend (`Bot.is_valid_risk_pct`) | Regla de negocio del 1 %; antes solo la validaba el front | Aceptar hasta 100 % |
| El agente pasa a la IA `effective_risk_pct` (su `risk_pct` acotado a `MAX_RISK_PCT`; inválido o ≤ 0 → 1 %) | Antes la IA usaba el `risk_pct` de la estrategia y el del agente se ignoraba | Mantener el de la estrategia |
| El nombre y el **modo de ejecución** se pueden cambiar en cualquier estado; el riesgo solo con el bot `stopped` | Renombrar no afecta la operación; pasar de Automático a Con aprobación es un freno que no debe esperar a detener el agente | Exigir `stopped` para todo |
| **Agentes sandbox como tipo propio** (2026-12-01): `mode = sandbox` en `bots` y `accounts`; cada sandbox tiene su cuenta interna (`mode = sandbox`, `exchange_id` = Binance, monto en `meta.demo_capital` y balance inicial, igual que el demo) y el `LiveExecutor` arma su cliente con las claves de testnet (`exchange_client.build_authenticated_client` decide por `account.mode`). No entra al fondo | Antes el sandbox era el interruptor global `LIVE_USE_SANDBOX`: mandaba **todos** los reales a la testnet, así que real y sandbox no podían convivir y configurarlos confundía | Mantener el interruptor global · meter los sandbox al fondo (habría mezclado saldos ficticios con el dinero de las personas) |
| **Agentes reales y demo** (2026-10-26): `live` = billetera de Binance, `paper` = dinero simulado con su propia cuenta de práctica interna (`demo_capital` en su `meta` y como balance inicial). El tipo se elige al crear y no cambia (`PUT` ya no acepta `mode`; fuera `BOT_MODE_ACCOUNT_MISMATCH`) | El negocio quiere simular con un monto sin pasar por ninguna billetera, a la par de los reales; reutilizar `accounts` mantiene la propiedad, el RiskGate y el 1 % sin cambio de esquema | `bots.user_id` + `bots.initial_capital` (unas 25 piezas y sus tests) · elegir cuenta en el asistente (retirado) |
| ~~En live, el símbolo del exchange de la cuenta (`BOT_EXCHANGE_ACCOUNT_MISMATCH`)~~ **Quitada el mismo 2026-10-26**: la plataforma opera solo con Binance ([M2](M02-MARKET-DATA.md)), así que cuenta y símbolo siempre coinciden | Con un solo exchange la regla no puede fallar | Mantenerla como código muerto |
| **Tres modos de ejecución** (`manual` por defecto, `approval`, `auto`) en una columna del bot | La persona decide cuánta autonomía da a cada agente; los agentes existentes siguen como antes | Un interruptor "automático sí/no" |
| ~~`auto` + live solo con `TRADING_LIVE_AUTO_ENABLED=true`~~ **Quitada el 2026-10-26**: un agente real puede ir en Automático | No debe existir una variable de entorno que apague lo real; solo el super admin crea y configura agentes | Mantener el interruptor por `.env` |
| Modos automáticos solo con timeframe ≥ `SIGNALS_AUTO_MIN_TIMEFRAME_SECONDS` (900 s = 15m) (`BOT_TIMEFRAME_TOO_SHORT_FOR_AUTOMATION`) | Un análisis de IA por vela de 1m dispararía el coste | Sin mínimo |
| Las señales automáticas usan la **última vela cerrada** (`AnalyzeService(as_of=candle_ts)`) | No decidir con una vela en formación, que todavía cambia | Analizar la última vela, cerrada o no |
| Una señal automática por vela: `signals.candle_ts` + `UNIQUE (bot_id, candle_ts)`; las manuales tienen `candle_ts = NULL` y no chocan | Idempotencia aunque dos ciclos coincidan; el `IntegrityError` se trata como "ya existe" | Comprobar solo en Python |
| La señal aprobada BUY/SELL de un agente `approval`/`auto` nace `pending` con `expires_at = ts + approval_ttl_minutes` (o `SIGNAL_APPROVAL_TTL_MINUTES` = 60) | Una señal vieja no debe ejecutarse tarde; la persona sabe cuánto tiene para decidir | Pendiente sin límite |
| `approval_ttl_minutes` entre 1 y 1440 (CHECK + Pydantic); `NULL` = valor global | Configurable por agente sin obligar a fijarlo | Solo valor global |
| Estados de decisión `not_required` → `pending` → `executing` → `executed` / `failed`, o `pending` → `rejected` / `expired` | Distinguir "nadie decidió" de "se aprobó pero no se pudo ejecutar" | Reutilizar `approved` |
| `SignalRepository.transition_decision` = **UPDATE condicional** (`WHERE decision_status IN from_statuses`) que devuelve si cambió la fila | Si la app y Telegram deciden a la vez, solo una decisión gana | Leer, comprobar y escribir (carrera) |
| `decision_reason` guarda el **código** del fallo; la API añade `decision_reason_message` con el texto de `SIGNAL_DECISION_ERROR_MESSAGES` ([M8](M08-ORDERS-EXECUTION.md)) | Los textos de UI viven en el backend | Traducir códigos en el front |
| El aviso por Telegram es un **hook** (`notify_pending`) post-commit, solo en modo `approval`, en `try/except` con log | Un fallo de Telegram no frena la señal; la señal aparece igual en la app | Enviar dentro de la transacción |
| Tope diario de análisis automáticos por usuario (`AGENT_MAX_AUTO_ANALYSES_PER_DAY` = 96) | Coste de la IA acotado aunque haya muchos agentes | Sin tope |
| `feature_set_id` es **por bot**, no global (migración `m07b`) | Cada bot usa su propio conjunto; se pasa al `AnalyzeService` | Un feature set global |
| Máquina de estados en la **entidad de dominio** (`stopped` / `running` / `paused` / `error`) | Las transiciones viven en un solo sitio y se testean sin BD | Validar transiciones en las rutas |
| Un bot nuevo siempre nace `stopped` (el asistente lo inicia después si se marca "Iniciarlo al crear") | Crear y operar son pasos distintos en la API | Crear ya activo |
| `paused` **sí** es activo (`is_active() = True`); las señales automáticas solo se generan con `running` | Pausado sigue con datos al día y se puede analizar a mano, pero no busca entradas solo | Pausa = inactivo |
| **Historial del agente en `audit_logs`** (2026-10-27), escrito por los servicios (crear, editar, iniciar/pausar/detener) y también por el risk gate ([M8](M08-ORDERS-EXECUTION.md), → `error` por drawdown, `user_id` NULL) y al desactivar al dueño ([M1](M01-AUTH.md), → `paused`, con el admin). El repo no hace commit: el evento entra en el commit del cambio | La tabla ya existía y nadie la usaba; la auditoría HTTP solo decía "un PUT a `/bots/5`", sin antes/después y sin los cambios que hace el sistema. Mismo commit = nunca un evento sin cambio ni un cambio sin evento | Tabla nueva `bot_events` (migración) · leer `http_audit_<año>` · columnas `updated_by` en `bots` (solo el último cambio) |
| Las señales rechazadas **también se persisten** con `approved=False` (acción `hold`) | Trazabilidad completa y base para medir el edge | Descartarlas |
| `features_hash`: SHA-256 del contexto de mercado | Huella para auditar con qué datos se generó cada señal | Guardar el snapshot completo |
| Servicio, modelo y latencia de la IA en **columnas propias** (`llm_provider`, `llm_model`, `llm_latency_ms`), además de `reasons.llm` | Con el pool rotativo cada señal la puede responder un servicio distinto; en columnas se puede filtrar y agregar por servicio sin leer JSON | Solo dentro de `reasons` (JSON) o reutilizar `model_version` (pensada para los modelos ML) |
| **Acción según la dirección de la estrategia** (2026-12-09): aprobada + `result.direction == "short"` → `sell`; si no, `buy`. Una `sell` con el SL **sobre** la entrada es una entrada en corto (`Signal.is_short_entry()`); el front y los avisos la llaman "Venta en corto" | La dirección la decide la estrategia ([M5](M05-STRATEGIES.md)), no los precios; la señal no necesita columna nueva porque el SL arriba ya la distingue de una venta que cierra | Inferirla de `entry` vs `stop_loss` (hasta el 2026-12-08) · columna `direction` en `signals` (migración sin necesidad) |
| `GenerateSignalService` invoca [M6](M06-AI-AGENT.md) vía `_build_analyze_service()` con repos propios y *prestados* | Reutiliza el agente sin duplicar su cableado | Llamar a `/api/agent/analyze` por HTTP |
| Hook de alertas post-commit, siempre en `try/except` ([M9](M09-ALERTS.md)) | Una alerta nunca debe abortar el flujo de trading | Alertas dentro de la transacción |
| **Compartir señales** = `bots.share_signals` (por agente, lo cambia quien puede editar el agente, en cualquier estado) + tabla `signal_subscriptions` (UNIQUE `bot_id, user_id`, `ON DELETE CASCADE`) | El dueño decide qué agente expone; compartir no toca la operación | Compartir todos los agentes del usuario |
| Quien sigue recibe **solo BUY/SELL aprobadas** por Telegram, sin botones ni tamaño de posición, cuenta o nombre del agente; el dueño nunca recibe este aviso | No ejecuta nada; el tamaño revela el capital y el nombre puede identificar al dueño | Copiar la orden en la cuenta del suscriptor (copy trading) |
| `GET /bots/shared` muestra estrategia, símbolo, timeframe, modo, estado y nº de suscriptores (+ `is_subscribed`, `is_mine`); nunca nombre, cuenta ni dueño | Se elige un agente por lo que hace, no por quién es | Mostrar nombre y dueño |
| Seguir un agente privado o inexistente → `BOT_NOT_FOUND` (404) | No revela qué agentes privados existen | 403 |
| Seguir **exige un canal**: correo activo en [M12](M12-NOTIFICATIONS.md), o Telegram activo y vinculado (`SUBSCRIPTION_TELEGRAM_REQUIRED` 422); sin ningún canal activo `SUBSCRIPTION_NO_CHANNEL` 503. No se puede seguir uno propio (`SUBSCRIPTION_OWN_BOT` 422) | Las señales llegan por correo y/o Telegram; los propios ya se ven en la app | Guardar la suscripción y avisar "cuando conectes" |
| Suscribirse y dejar de seguir son **idempotentes** (200 con `{bot_id, is_subscribed, subscribers_count}`) | Un doble clic o una pestaña vieja no es un error para la persona | 409 `SUBSCRIPTION_EXISTS` |
| Al **apagar** Compartir señales las suscripciones **se conservan**: el hook no envía nada (mira `share_signals`) y el agente sale del listado; si se vuelve a compartir, siguen recibiendo. Dejar de seguir funciona aunque ya no se comparta | Un apagado por error no hace perder a quienes lo seguían | Borrar las suscripciones al apagar |
| Hook `notify_subscribers` post-commit en `GenerateSignalService`, en `try/except`, solo si `share_signals` y la señal `is_actionable()` (manual, Con aprobación o Automático por igual) | Igual que las alertas: un fallo de Telegram no frena la señal | Enviar dentro de la transacción |
| `read_scope(identity)` / `write_scope(identity)` (antes `owner_scope`) viven en `app/common/security/jwt/role_guard.py` (antes en `rest/bots/routes.py`); desde 2026-10-22 crear, editar, iniciar/pausar/detener, "Actualizar datos" y "Analizar ahora" exigen super admin | Lo usan bots, signals, orders, agent y alerts | Copiarlo en cada router |

## Avance

| Métrica | Valor | Evidencia |
|---|---|---|
| Alcance original | **100 %** (11/11) | CRUD, estados, señales, trazabilidad, nombre, propiedad, validaciones, UI y 55 tests. Además, 6 entregables del modo de ejecución (2026-10-19) |
| Madurez | **≈ 81 %** | Funcionalidad 95 · Tests 65 · Seguridad 90 · Operación 75 |

- **Funcionalidad (95):** flujo guiado de punta a punta y tres modos de ejecución; señales automáticas por vela cerrada, aprobación en app o Telegram, ejecución automática. Falta el resumen por agente (PnL, win rate).
- **Tests (65):** los 55 tests siguen (solo se ajustó la llamada a `analyze` en `test_generate_signal_service.py`), pero **nada nuevo está cubierto**: `execution_mode_rules`, `pending`/`expires_at` en `GenerateSignalService`, `transition_decision`, `ListPendingSignalsService`, el ciclo del scheduler y la UI.
- **Seguridad (90):** propiedad en todas las rutas (también en `/signals/pending` y al aprobar); UPDATE condicional para la decisión; solo el super admin crea y configura agentes; rate limit por usuario en `POST /api/signals/generate` ([M6](M06-AI-AGENT.md)) y en `POST /api/bots/{id}/market/sync`; `risk_params` con máximo 20 claves.
- **Operación (75):** el scheduler (proceso líder) genera, caduca y ejecuta solo, con tope diario por usuario, timeframe mínimo y descarte de datos viejos; todo configurable por entorno. Sin métricas del ciclo ni avisos cuando un agente automático falla seguido.

## Posibles mejoras

| Prioridad | Mejora | Esfuerzo |
|---|---|---|
| Alta | Tests de `execution_mode_rules`, `GenerateSignalService` con `candle_ts`/pending/hook, `SqlAlchemySignalRepository.transition_decision`/`expire_pending` (con BD), `ListPendingSignalsService` y `execution_cycle` (`_closed_candle_to_analyze`) | M |
| Media | Tests de propiedad (usuario vs admin), de `CreateBotService` / `UpdateBotService` (validaciones) y de rutas REST | S |
| Media | Pasar a `error` (o volver a Con aprobación) un agente Automático tras N fallos seguidos de ejecución, y avisarlo | M |
| Media | Pérdida diaria máxima y nº máximo de operaciones por agente (el drawdown total ya existe en el RiskGate de [M8](M08-ORDERS-EXECUTION.md)) | M |
| Media | Resumen por agente en la tarjeta (PnL, nº de operaciones, win rate) | M |
| Media | El tope diario cuenta **todas** las señales del día de los agentes del usuario (también las de "Analizar ahora"); separarlas si hace falta | S |
| Baja | Paginación y filtros por fecha/acción/decisión en el listado de señales | S |
| Baja | Duplicar un agente desde el detalle | S |

## Fuera de alcance y pendientes conocidos

- Editar símbolo, estrategia, cuenta o conjunto de un agente ya creado (se crea otro).
- Avisar por Telegram las señales que ejecuta un agente Automático (solo se avisa en Con aprobación; las alertas de [M9](M09-ALERTS.md) siguen disponibles).
- Tabla `predictions` (diferida desde [M6](M06-AI-AGENT.md); sin modelo ORM todavía).
- Tabla `portfolio_snapshots` (por bot; tiene modelo ORM en `accounts/infrastructure/portfolio_snapshot_model.py`, pero ningún servicio la escribe).

## Detalle técnico

### Tablas en BD
| Tabla | Acción | Nota |
|-------|--------|------|
| `bots` | WRITE | CRUD + state machine (stopped/running/paused/error); `name VARCHAR(80) NOT NULL`; `share_signals TINYINT(1) NOT NULL DEFAULT 0` (señales compartidas); `execution_mode VARCHAR(16) NOT NULL DEFAULT 'manual'` (CHECK `chk_bots_execution_mode`: manual \| approval \| auto); `approval_ttl_minutes INT NULL` (CHECK `chk_bots_approval_ttl`: NULL o 1–1440) |
| `signals` | WRITE | Señales generadas por bot (buy/sell/hold + precios + servicio/modelo/latencia de la IA). Decisión: `decision_status VARCHAR(16) NOT NULL DEFAULT 'not_required'` (CHECK: not_required \| pending \| executing \| executed \| rejected \| expired \| failed), `expires_at`, `decided_at` (`TIMESTAMP(6)`), `decided_by_user_id BIGINT` (FK `fk_signals_decided_by` → users; NULL = automático), `decision_channel VARCHAR(16)` (CHECK: app \| telegram \| auto), `decision_reason VARCHAR(64)`, `candle_ts TIMESTAMP(6)` + `UNIQUE uq_signals_bot_candle (bot_id, candle_ts)`, índice `idx_signals_decision_status (decision_status, expires_at)` |
| `audit_logs` | WRITE/READ | Historial del agente (2026-10-27): `bot_id`, `user_id` (NULL = sistema), `event_type` (`BOT_CREATED` · `BOT_UPDATED` · `BOT_STATUS_CHANGED`), `ts`, `data` JSON. Ya existía (migración inicial, modelo en `app/common/audit/audit_log_model.py`); índice `idx_audit_logs_bot_ts (bot_id, ts)` |
| `signal_subscriptions` | WRITE | Quién sigue qué agente compartido: `id`, `bot_id` (FK `fk_signal_subscriptions_bot` → bots, CASCADE), `user_id` (FK `fk_signal_subscriptions_user` → users, CASCADE), `created_at TIMESTAMP(6)`; `UNIQUE uq_signal_subscriptions_bot_user (bot_id, user_id)`, índice `idx_signal_subscriptions_user` |
| `users` | READ | `telegram_chat_id` para exigir Telegram al suscribirse si el correo está apagado ([M1](M01-AUTH.md)) |
| `strategies` | READ | Validar al crear y construir AnalyzeService (M5) |
| `accounts` | READ | Propiedad, estado y modo; capital (M4) |
| `account_balances` | READ | Balance más reciente (M4) |
| `candles` | READ | Última vela (M2) y última vela cerrada (scheduler) |
| `candle_features` | READ | Features del feature_set del bot (M3) |
| `feature_sets` | READ | Validar existencia y compatibilidad (M3) |
| `symbols` | READ | Validar que exista y esté activo (M2) |
| `timeframes` | READ | Validar (M2); `seconds` para las reglas del modo de ejecución |

### Modelos ORM (`app/modules/bots/infrastructure/`)
| Archivo | Clase ORM | Tabla |
|---------|-----------|-------|
| `bot_model.py` | `BotModel` | `bots` |
| `signal_model.py` | `SignalModel` | `signals` |
| `signal_subscription_model.py` | `SignalSubscriptionModel` | `signal_subscriptions` |

Registrados en: `app/extensions/db/models_registry.py`

### Migraciones
- Columnas de precio en `signals` y `bots.feature_set_id`: en la migración inicial de Alembic.
- `bots.name`: revisión `m07 add name to bots` (columna nullable → backfill `CONCAT('Agente #', id)` → NOT NULL).
- `signals.llm_provider VARCHAR(32)`, `llm_model VARCHAR(128)`, `llm_latency_ms INT` (nullable, después de `features_hash`): revisión `a4e81c5d27f9` `m07 signals llm provider model latency`, escrita a mano.
- **Pendiente de generar** (lo hace el usuario con `alembic revision --autogenerate`): `bots.share_signals` (revisar que lleve `server_default 0`) y la tabla `signal_subscriptions`.
- `3ab876777d1b` `m07 modo sandbox` (2026-12-01; CHECK a mano porque autogenerate no los detecta): `chk_bots_mode` y `chk_accounts_mode` admiten `sandbox`; comentario de `bots.mode`. El downgrade se detiene si quedan agentes o cuentas `sandbox`.
- `f51e2dad9c13` `m07 execution mode and signal decisions` (escrita a mano, con `AFTER` y los CHECK que autogenerate no detecta): columnas y CHECK de `bots` y `signals` de arriba; además `positions.stop_loss/take_profit/signal_id` ([M8](M08-ORDERS-EXECUTION.md)) y `users.telegram_chat_id/telegram_link_hash/telegram_link_expires_at` ([M1](M01-AUTH.md)). Los agentes existentes quedan en `manual`. `downgrade()` real.

### Dominio
- `Bot.VALID_EXECUTION_MODES`, `AUTOMATED_EXECUTION_MODES = ("approval", "auto")`, `is_valid_execution_mode()`, `is_automated()`, `effective_risk_pct`, `max_notional` (de `risk_params.max_notional`, > 0 o `None`).
- `Bot.share_signals` (bool, `False` por defecto). `SignalSubscription` (`domain/signal_subscription_entity.py`): `id`, `bot_id`, `user_id`, `created_at`.
- `Signal.VALID_DECISION_STATUSES`, `VALID_DECISION_CHANNELS`, `is_actionable()` (aprobada y BUY/SELL), `is_pending()`, `is_expired_at(now)`.
- `Signal.is_short_entry()` (2026-12-09): `sell` con `stop_loss > entry_price`. `compute_rr_ratio()` en espejo: `|TP − entry| / |entry − SL|` con los niveles del lado correcto (largo SL < entry < TP; corto TP < entry < SL); `None` si no son coherentes.

### Repositorios
| Domain (interfaz) | Infrastructure (impl) |
|-------------------|-----------------------|
| `domain/bot_repository.py` | `infrastructure/bot_repository_impl.py` → `SqlAlchemyBotRepository` (incluye `list_by_account_ids`) |
| `domain/signal_repository.py` | `infrastructure/signal_repository_impl.py` → `SqlAlchemySignalRepository` |
| `domain/signal_subscription_repository.py` | `infrastructure/signal_subscription_repository_impl.py` → `SqlAlchemySignalSubscriptionRepository` (`list_by_bot`, `list_bot_ids_by_user`, `count_by_bot_ids`, `exists`, `create`, `delete`) |
| `domain/bot_history_repository.py` | `infrastructure/bot_history_repository_impl.py` → `SqlAlchemyBotHistoryRepository` (`record` sin commit, con `flush`; `list_by_bot(bot_id, page)` con LEFT JOIN a `users` para el nombre) |

Historial (`domain/bot_history.py`): `BotHistoryEntry` (`id`, `bot_id`, `event_type`, `ts`, `data`, `user_id`, `user_name`), constantes `BOT_CREATED` / `BOT_UPDATED` / `BOT_STATUS_CHANGED`, motivos `REASON_MAX_DRAWDOWN` (`BOT_MAX_DRAWDOWN_REACHED`) y `REASON_OWNER_DISABLED` (`OWNER_DISABLED`), y `status_change_data(from, to, reason)`. `data` de cada evento: `{mode, execution_mode, risk_pct}` · `{changes: {campo: [antes, después]}}` (campos `name`, `risk_params`, `execution_mode`, `approval_ttl_minutes`, `share_signals`; solo si algo cambió) · `{from, to, reason?}`.

`BotRepository.list_shared()`: agentes con `share_signals = True`.

Nuevos en `SignalRepository`: `exists_for_candle(bot_id, candle_ts)`, `count_created_since(bot_ids, since)`, `list_by_decision_status(status, bot_ids=None, limit=100)` (máx. 500), `transition_decision(signal_id, from_statuses, to_status, **fields) -> bool`, `expire_pending(now) -> list[int]`.

### Servicios (`app/modules/bots/services/`)
| Subdir | Servicios |
|--------|-----------|
| `bots/` | `list_bots_service.py`, `get_bot_service.py`, `create_bot_service.py`, `update_bot_service.py`, `update_bot_status_service.py`, `list_bot_history_service.py` (`ListBotHistoryService.list(bot_id, page, owner_id)`, mismo acceso que el detalle), `bot_access.py` (`find_accessible_bot`: regla de propiedad compartida; `bot_owner_id`), `execution_mode_rules.py` (`check_execution_mode(bot, timeframe_seconds)`, compartida por crear y editar) |
| `signals/` | `list_signals_service.py`, `generate_signal_service.py` (`generate(bot_id, owner_id=None, candle_ts=None)`), `list_pending_signals_service.py` (`ListPendingSignalsService.list(owner_id, limit)` → `PendingSignal(signal, bot)`; excluye las vencidas que el scheduler aún no marcó) |
| `subscriptions/` | `list_shared_bots_service.py` (`ListSharedBotsService.list(user_id)` → `SharedBot`), `subscribe_to_bot_service.py` (`SubscribeToBotService.subscribe(bot_id, user_id)` → `SubscriptionState`), `unsubscribe_from_bot_service.py` (`UnsubscribeFromBotService.unsubscribe(bot_id, user_id)`) |

Todos los servicios que reciben un `bot_id` aceptan `owner_id` (`None` = admin o scheduler, sin restricción).

`check_execution_mode`: `BOT_INVALID_EXECUTION_MODE` · `BOT_INVALID_APPROVAL_TTL` · `BOT_TIMEFRAME_TOO_SHORT_FOR_AUTOMATION` (422). `UpdateBotService` lo vuelve a correr en cada `PUT` (con el timeframe del bot).

`CreateBotService` (2026-10-26): recibe `requester_user_id` y `demo_capital` (sin `account_id`); en real llama a `check_live_wallet` (desde 2026-11-27; antes `ensure_wallet`) con `build_live_wallet_checker` ([M4](M04-ACCOUNTS-PORTFOLIO.md)); `UpdateBotStatusService` recibe el mismo checker y aplica `BOT_PERPETUAL_LIVE_TAKEN` (409) sobre la billetera; en demo crea la cuenta de práctica y su balance (`AccountBalanceRepository`) en la misma transacción. Códigos nuevos: `BOT_INVALID_DEMO_CAPITAL`, `BOT_DEMO_CAPITAL_ONLY_DEMO` (422), `BOT_WALLET_UNAVAILABLE` (409). Desde el 2026-12-09: `BOT_SHORT_NEEDS_PERPETUAL` (422, `strategy.is_short` y el símbolo no es perpetuo) y la compatibilidad exige `is_compatible(rules, outputs)` **y** `level_feature_keys(parameters) ⊆ outputs` (`BOT_FEATURE_SET_INCOMPATIBLE`). `services/bots/demo_capital.py` → `attach_demo_capital` completa `Bot.demo_capital` (solo presentación) en `GetBotService` y `ListBotsService`.

Provider: `app/modules/bots/providers/bot_provider.py` → `BotServiceFactory`
- Repos propios: `SqlAlchemyBotRepository`, `SqlAlchemySignalRepository`
- Repos borrowed: M2 (candle/symbol/timeframe), M3 (feature_set/candle_feature), M4 (account/balance), M5 (strategy)
- `_build_analyze_service()` instancia M6 AnalyzeService con todos sus deps (sin `AGENT_MAX_ENTRY_ATR_DISTANCE` desde el 2026-12-09)
- `generate_signal()` inyecta `build_evaluate_alerts_service(session)`, `notify_pending=build_signal_approval_notifier(session).notify`, `notify_subscribers=build_shared_signal_notifier(session).notify` ([M9](M09-ALERTS.md)) y `SIGNAL_APPROVAL_TTL_MINUTES`
- `list_shared_bots()`, `subscribe_to_bot()` (con `SqlAlchemyUserRepository` de [M1](M01-AUTH.md)), `unsubscribe_from_bot()`
- `SqlAlchemyBotHistoryRepository` compartido (misma sesión) por `create_bot()`, `update_bot()`, `update_bot_status()` y `list_bot_history()`. `UpdateBotService.update` y `UpdateBotStatusService.transition` reciben `actor_user_id` (la ruta pasa `identity["user_id"]`). Fuera de bots lo inyectan `OrderServiceFactory.risk_gate()` y `AuthServiceFactory.update_user_status()`

### Ciclo de ejecución del scheduler (`app/modules/scheduler/execution_cycle.py`)
`run_execution_cycle()` corre después de `run_cycle()` (velas + indicadores, [M2](M02-MARKET-DATA.md)), solo en el proceso líder (`SchedulerLock`). Cada paso está aislado: si uno falla, los demás corren.
1. **Señales automáticas** — agentes `running`, `approval`/`auto`, con `feature_set_id` y cuenta. Por agente (una sesión cada uno): última vela **cerrada** (`ts ≤ ahora − timeframe`); se omite si el timeframe es menor al mínimo, si la vela tiene más de **2 timeframes** de antigüedad (descarga caída), si sus indicadores aún no están calculados o si ya hay señal para esa vela; tope diario por usuario (`AGENT_MAX_AUTO_ANALYSES_PER_DAY`, cuenta las señales creadas desde las 00:00 UTC). `generate(owner_id=None, candle_ts=...)`; en `auto` y `pending` → `ExecuteSignalService.execute(channel="auto", decided_by_user_id=None)`.
2. **Caducar pendientes** — `expire_pending(utc_now())`.
3. **Reconciliar órdenes** — `ReconcileOrdersService.run()` ([M8](M08-ORDERS-EXECUTION.md)): órdenes live abiertas, SL nativos y respuestas perdidas.
4. **Proteger posiciones** — `ProtectPositionsService.run()` ([M8](M08-ORDERS-EXECUTION.md)).
5. **Telegram en polling** — si Telegram está activo en modo `polling` ([M12](M12-NOTIFICATIONS.md), [M9](M09-ALERTS.md)).

### Settings (`app/common/config/settings.py`)
```
SIGNAL_APPROVAL_TTL_MINUTES=60           # vencimiento si el agente no fija approval_ttl_minutes
SIGNALS_AUTO_MIN_TIMEFRAME_SECONDS=900   # timeframe mínimo de los modos automáticos (15m)
AGENT_MAX_AUTO_ANALYSES_PER_DAY=96       # análisis automáticos por usuario y día
```

### Endpoints REST
| Método | Ruta | Auth | Nota |
|--------|------|------|------|
| GET | `/api/bots` | token | Usuario: sus bots (opcional `account_id` propio). Admin: todos, por `account_id`, por dueño (`user_id`, ignorado para usuarios) o los suyos con `?mine=true`. Filtros `status`, `mode` (`BOTS_INVALID_FILTER` 422). Más reciente primero (`created_at`, `id` desc). Paginación opt-in: con `page` (≥ 1) y `page_size` (1–100, 20 por defecto) `data` pasa a ser `{items, pagination: {total, page, page_size, total_pages}}` (`build_paginated_response`); sin `page`, la lista de siempre (catálogo que usan muchas pantallas) |
| POST | `/api/bots` | super admin | Crea agente (`name` obligatorio; siempre inicia en stopped). `mode` `live` (real, billetera de Binance) o `paper` (demo, con `demo_capital` > 0 obligatorio). Sin `account_id`. Opcionales `execution_mode` (default `manual`) y `approval_ttl_minutes` (1–1440). La respuesta de los bots trae `demo_capital` (texto o `null`) |
| GET | `/api/bots/{id}` | token | Detalle (404 si no es del usuario); incluye `execution_mode` y `approval_ttl_minutes` |
| GET | `/api/bots/{id}/history` | token | Historial del agente, más reciente primero, paginado (`page` ≥ 1, `page_size` 1–100): `data: {items: [{id, event_type, ts, data, user_id, user_name}], pagination}`; `user_name` null = el sistema. Mismo acceso que el detalle (404 `BOT_NOT_FOUND` si no lo puede ver) |
| GET | `/api/bots/shared` | token | Agentes que comparten señales (de cualquier usuario): `id`, `strategy_name`, `symbol`, `timeframe` (+ sus IDs), `mode`, `status`, `subscribers_count`, `is_subscribed`, `is_mine`. Sin nombre, cuenta ni dueño. Declarada antes de `/{bot_id}` |
| PUT | `/api/bots/{id}` | token | `name`, `execution_mode`, `approval_ttl_minutes` y `share_signals` en cualquier estado (enviar `approval_ttl_minutes: null` lo borra); `mode`/`risk_params` solo si stopped |
| POST | `/api/bots/{id}/start` | token | Transición → running |
| POST | `/api/bots/{id}/pause` | token | Transición → paused |
| POST | `/api/bots/{id}/stop` | token | Transición → stopped |
| POST | `/api/bots/{id}/market/sync` | token | "Actualizar datos": descarga 500 velas del símbolo/timeframe del agente (ccxt, M2) y recalcula sus indicadores (M3). 404 si no es del usuario; rate limit 3/min por usuario (`market_sync_rate_limiter`). Devuelve `rows_fetched` y `rows_calculated` (null sin conjunto) |
| POST | `/api/bots/{id}/subscription` | token | Seguir un agente compartido (idempotente). 404 `BOT_NOT_FOUND` si no existe o no comparte; 422 `SUBSCRIPTION_OWN_BOT` · `SUBSCRIPTION_TELEGRAM_REQUIRED`; 503 `SUBSCRIPTION_NO_CHANNEL`. Devuelve `{bot_id, is_subscribed, subscribers_count}` |
| DELETE | `/api/bots/{id}/subscription` | token | Dejar de seguir (idempotente; funciona aunque el agente ya no comparta). 404 si no hay suscripción y el agente no comparte |
| GET | `/api/signals` | token | Lista señales (requiere `?bot_id=`; 404 si el bot no es del usuario; `limit` 1–500). Más reciente primero (`ts`, `id` desc). Paginación opt-in: con `page` (≥ 1) y `page_size` (1–100, 20 por defecto) `data` pasa a ser `{items, pagination: {total, page, page_size, total_pages}}` (`build_paginated_response`); sin `page`, la lista de siempre hasta `limit` |
| GET | `/api/signals/pending` | token | Señales `pending` de mis agentes, con `bot_name` y `bot_mode`. `?mine=true` por defecto (también para admin); `mine=false` → admin ve todas. `limit` 1–200 (50) |
| POST | `/api/signals/generate` | token | Genera señal invocando M6 ("Analizar ahora"); rate limit por usuario (`AGENT_ANALYSES_PER_MINUTE`) |
| POST | `/api/signals/{id}/approve` · `/reject` | token | Viven en [M8](M08-ORDERS-EXECUTION.md) (`orders/rest/signal_decisions`) |

`_bot_to_dict` incluye `share_signals`. `_signal_to_dict` añade `decision_status`, `expires_at`, `decided_at`, `decision_channel`, `decision_reason`, `decision_reason_message` y `candle_ts`.

`read_scope(identity)` (lecturas: `None` para super admin y socio) y `write_scope(identity)` (escrituras: `None` solo para super admin) vienen de `app.common.security.jwt`.

Routers registrados en `app/app_factory.py` (dentro de `api_routers`, con `prefix=settings.API_PREFIX`). `signals_router` va antes de `signal_decisions_router` para que `GET /signals/pending` no choque con rutas `/signals/{id}`.

### Frontend (`frontend/src/modules/bots/`)
| Ruta | Archivo de ruta | Página / componentes |
|-----|----------|----|
| `/#/live-agents` (agentes reales) | `routes/_app/live-agents.lazy.tsx` | `pages/live-agents.tsx` + `components/agents-board.tsx` + `components/agent-card.tsx` + `components/agent-price.tsx` (`hooks/use-symbol-snapshot.ts`) + `components/agents-empty-state.tsx` |
| `/#/{live,sandbox,demo}-agents/new` | `routes/_app/{live,sandbox,demo}-agents/new.tsx` (`agentNewSearchSchema`) + `new.lazy.tsx` (`ManagerGuard`, `<AgentNewPage mode>`) | `pages/agent-new.tsx` + `components/agent-wizard/{choice-card,symbol-step,strategy-step,account-step}.tsx` + `components/execution-mode-picker.tsx` + `shared/components/stepper.tsx` |
| `/#/{live,sandbox,demo}-agents/:id` | `routes/_app/{live,sandbox,demo}-agents/$agentId.tsx` (`agentDetailSearchSchema`) + `$agentId.lazy.tsx` (`<AgentDetailPage mode>`; sandbox y demo con `StaffGuard`) | `pages/agent-detail.tsx` + `components/{agent-history-tab,agent-controls,analyze-now-button,signals-table,signal-detail-sheet,signal-decision-actions,execution-mode-card,approval-ttl-field,share-signals-card,agent-market-tab}.tsx` (Mercado: `useSyncBotMarketMutation`, invalida velas e indicadores) |
| `/#/track-record` (sección) | `routes/_app/track-record.lazy.tsx` | `orders/pages/track-record.tsx` + `components/shared-agents-section.tsx` (reutiliza `TelegramLinkDialog` de `app-shell`) |
| `/#/agents`, `/#/agents/new`, `/#/bots`, `/#/admin/bots`, `/#/agent` | `routes/_app/agents/{index,new}.tsx`, `routes/_app/{bots,agent}.tsx`, `routes/_app/admin/bots.tsx` | Redirecciones (`beforeLoad` + `redirect`; `new` conserva `symbol_id`/`strategy_id` y usa `?mode=`) |
| `/#/agents/:id` | `routes/_app/agents/$agentId.lazy.tsx` | `pages/agent-redirect.tsx` (busca el agente y redirige a la ruta de su tipo, conserva `?tab=`) |

- API: `api/bots.api.ts` (`listBots({account_id, mine, mode})`, `getBot`, `createBot`, `updateBot`, transiciones, `listSignals`, `generateSignal`, `listPendingSignals`, aprobar/rechazar, `listSharedBots`, `subscribeToBot`, `unsubscribeFromBot`; tipos `SharedBot`, `BotSubscription`, `BotExecutionMode`, `SignalDecisionStatus`, `SignalDecisionChannel`).
- Paginación en el servidor (2026-10-20): `listSignalsPage` / `useSignalsPageQuery` (pestaña Señales, `SignalsTable`); claves `[..., 'page', filtros, {page, page_size}]` bajo `BOTS_QUERY_KEY` / `SIGNALS_QUERY_KEY` (las mutaciones existentes las invalidan) con `keepPreviousData`. La pestaña Órdenes del detalle usa `useOrdersPageQuery` de [M8](M08-ORDERS-EXECUTION.md). `useBotsQuery` (lista completa) sigue siendo el catálogo de nombres.
- Historial (2026-10-27): `listBotHistory(id, page)` → `useBotHistoryQuery(botId, page)` con clave `[...BOTS_QUERY_KEY, 'history', botId, page]` (crear, editar e iniciar/pausar/detener ya invalidan `BOTS_QUERY_KEY`); `AgentHistoryTab` (DataTable paginado en el servidor); textos en `lib/bot-history-labels.ts` (`describeHistoryEntry`).
- Queries: `useBotsQuery`, `useMyBotsQuery` (`?mine=true`), `useBotsByModeQuery(mode, { enabled })` (las tres listas e Inicio), `useBotQuery`, `useSignalsQuery`, `usePendingSignalsQuery` (clave bajo `SIGNALS_QUERY_KEY`, `refetchInterval` 30 s), `useSharedBotsQuery` (`SHARED_BOTS_QUERY_KEY`, bajo `BOTS_QUERY_KEY`: editar un agente la refresca). Mutations: create, update, transition, generate signal, `useApproveSignalMutation`, `useRejectSignalMutation`, `useSubscribeToBotMutation`, `useUnsubscribeFromBotMutation` (invalidan `SHARED_BOTS_QUERY_KEY`).
- `ShareSignalsCard` (Configuración): casilla "Compartir las señales de este agente" con `useUpdateBotMutation({share_signals})`; el nº de suscriptores sale de `useSharedBotsQuery` (solo se pide si comparte). `hooks/use-bot-transition.ts` centraliza las transiciones con sus toasts.
- Componentes del modo de ejecución: `ExecutionModePicker` (3 `ChoiceCard`; aviso en rojo para Automático + live), `ExecutionModeCard` (Configuración; Automático abre `AlertDialog` "¿Activar el modo Automático?"; en Con aprobación muestra `ApprovalTtlField`), `ApprovalTtlField` (`components/approval-ttl-field.tsx`: campo "Minutos para aprobar", entero 1–1440 como el backend, vacío = valor por defecto del servidor (`approval_ttl_minutes: null` → `SIGNAL_APPROVAL_TTL_MINUTES`); guarda con `useUpdateBotMutation`), `ExecutionModeBadge` y `SignalDecisionBadge` (en `bot-badges.tsx`; columna **Ejecución** de `SignalsTable`), `SignalDecisionActions` (Aprobar / Descartar, cuenta atrás cada 30 s, confirmación extra en live), `PendingSignalsCard` (dashboard; se oculta sin pendientes).
- `lib/agent-wizard.ts`: compatibilidad estrategia ↔ conjunto (mismo criterio que `rule_keys` del backend), conjunto recomendado, timeframe y riesgo de la estrategia, nombre sugerido.
- `lib/bots-labels.ts`: `describeBot(bot)` = nombre; `describeBotMarket(bot, catalogs)` = `BTC/USDT · 1h`; `EXECUTION_MODE_LABELS` (Manual / Con aprobación / Automático), `EXECUTION_MODE_DESCRIPTIONS`, `SIGNAL_DECISION_LABELS` (— / Por aprobar / Enviando orden / Ejecutada / Descartada / Vencida / No ejecutada), `DECISION_CHANNEL_LABELS`; motivos de rechazo `LEVELS_UNAVAILABLE` (2026-12-09) y, para las señales anteriores, `INCONSISTENT_LEVELS` y `ENTRY_TOO_FAR`. `signalActionLabel(signal)` (2026-12-09): "Venta en corto" si es `sell` con el SL sobre la entrada; si no, la etiqueta de la acción. `SignalActionBadge` (`bot-badges.tsx`) recibe `entryPrice` y `stopLoss` para decidirlo (tarjeta del agente, tabla y detalle de señales, pendientes, Analizar ahora). `isFeatureSetCompatible` (`lib/agent-wizard.ts`) suma `atr_14` y `bb_mid` como el backend.

### Corrección de rutas

> Los routers declaran `prefix="/bots"` y `prefix="/signals"` y `app_factory.py` les añade `/api`. En el front se escriben sin `/api`.

## Gotchas críticos

- **Agentes sandbox (2026-12-01):** sin `BINANCE_TESTNET_API_KEY` / `BINANCE_TESTNET_API_SECRET` no se crean ni se inician (`BOT_SANDBOX_NOT_CONFIGURED`, 409; sin Binance en `exchanges`, `BOT_SANDBOX_UNAVAILABLE`). La revisión la hace `CheckSandboxService` de [M4](M04-ACCOUNTS-PORTFOLIO.md) (`build_sandbox_checker`) traducida en `services/bots/sandbox_rule.py`. En perpetuos, la testnet de Futuros usa claves distintas a la de Spot: con claves de Spot el perpetuo falla al ordenar. `perpetual_taken_by_other` compara por **modo** (todos los sandbox comparten la cuenta de Futuros de la testnet aunque cada uno tenga su cuenta interna): `BOT_PERPETUAL_SANDBOX_TAKEN`. Lo que "va al exchange" se pregunta con `Bot.uses_exchange()` (live o sandbox): reconciliación, SL nativo, funding y cancelar órdenes. El capital del 1 % de un sandbox es su saldo libre interno, fijo como en demo (las órdenes que van al exchange no escriben balances internos).
- **Billetera lista para agentes reales (2026-11-27):** antes se podía crear e iniciar un agente real sin `BINANCE_API_KEY` / `BINANCE_API_SECRET` y cada orden fallaba después con `EXCHANGE_CREDENTIALS_MISSING`. Ahora `CreateBotService` (rama `live`) y `UpdateBotStatusService` (→ `running` con `mode = live`) llaman a `check_live_wallet` (`services/bots/live_wallet_rule.py`), que usa `build_live_wallet_checker` de [M4](M04-ACCOUNTS-PORTFOLIO.md) y responde 409: `BOT_WALLET_NOT_CONFIGURED` (faltan las llaves), `BOT_WALLET_UNAVAILABLE` (no se pudo armar la billetera), `BOT_WALLET_AUTH_FAILED` (la última sincronización dio `WALLET_EXCHANGE_AUTH_FAILED` / `WALLET_CREDENTIALS_MISSING`) y `BOT_WALLET_NOT_VERIFIED` (nunca se sincronizó). No llama a Binance: usa `platform_wallet`. Un fallo de red en la última sincronización no bloquea. Pausar y detener nunca se bloquean. En el front, el paso "Con qué dinero" de un agente real lee `GET /api/wallet` (`live_ready`, `live_block_msg`), muestra la alerta con enlace a Billetera y deshabilita Continuar y Crear agente.
- **Perpetuos en live (2026-10-26):** se permiten, pero **uno por cuenta y símbolo** (`BOT_PERPETUAL_LIVE_TAKEN` 409, `live_perpetual_rule.perpetual_taken_by_other`, cuenta cualquier estado): Binance une la posición y el funding del símbolo (modo one-way: una posición neta, larga o corta). El asistente acepta `?symbol_id=` (desde Explorar mercados) y, con un perpetuo, avisa que opera en la billetera de Futuros a 1x, en compra o en venta en corto según la estrategia (`MoneyStep`).
- **Tamaño a 1x:** `AnalyzeService` recorta `position_size` a `capital / entrada` (nunca más nocional que el capital); con un stop muy cerca el riesgo real queda por debajo del 1 %.
- **Seed `bots`:** dos agentes demo (paper) detenidos para el super admin ("Oro — tendencia 4h" con Tendencia Metales y "BTC — tendencia 1h" con EMA Trend Follower, conjunto Tendencia), cada uno con su cuenta de práctica "Demo · <nombre>" y 10.000 USDT, idempotente por (user_id, nombre de la cuenta) y (account_id, name). Quedan en `manual`.
- **Modo automático sin señales:** un agente `approval`/`auto` no genera nada si está `paused`, si su timeframe es < 15m, si la descarga de velas va atrasada (> 2 timeframes) o si el usuario llegó al tope diario. El log del scheduler (`[Execution]`) dice cuál fue.
- **`GET /signals/pending` y admin:** por defecto (`mine=true`) el admin también ve solo las suyas; para todas, `?mine=false`.
- **Pendientes vencidas:** la API las oculta en cuanto vence `expires_at`, pero en BD siguen `pending` hasta el siguiente ciclo del scheduler, que las marca `expired`.
- `ServiceResult` almacena el error en `result.error.code` (NO `result.code`).
- `feature_set_id` es por bot, NO global. El bot pasa su propio `feature_set_id` al AnalyzeService.
- El bot `paused` ES activo (`is_active() = True`), pero no genera señales automáticas.
- Señales rechazadas siempre se persisten con `approved=False`.
- **Dirección (2026-12-09):** la acción sale de la estrategia (`result.direction`), ya no de comparar entry y SL. Una SELL de una estrategia en corto **abre un corto** en un perpetuo; con una posición contraria abierta, la señal la **cierra** en vez de abrir otra ([M8](M08-ORDERS-EXECUTION.md)). Las SELL viejas (sin SL sobre la entrada) solo cierran lo que haya.
- **Estrategia en corto sobre spot:** `BOT_SHORT_NEEDS_PERPETUAL` al crear. Un agente creado antes con una estrategia `trend_down` (que ahora cuenta como corto) sobre spot falla en cada análisis con `AGENT_SHORT_NEEDS_PERPETUAL` ([M6](M06-AI-AGENT.md)): crear otro sobre el perpetuo.
- **Agentes existentes y el conjunto de indicadores:** desde el 2026-12-09 un conjunto sin `atr_14` (o sin `bb_mid` con TP en la banda media) es incompatible; los agentes ya creados con uno así fallan con `AGENT_FEATURE_SET_INCOMPATIBLE`. Los tres conjuntos sembrados calculan ATR.
- **Admin y `GET /api/bots`:** sin filtros recibe **todos** los bots del sistema. En pantallas de usuario usar `useMyBotsQuery` (`?mine=true`), nunca `useBotsQuery()` a secas.
- **Compatibilidad en dos lados:** el front filtra conjuntos con `isFeatureSetCompatible` y el backend valida con `indicator_catalog.is_compatible`. Si cambia el formato de las reglas, actualizar ambos.
- **`llm_*` en NULL:** las señales rechazadas por régimen o reglas no consultan a la IA, y las anteriores al 2026-10-19 no lo tienen; el detalle oculta "Consulta a la IA" si `llm_provider` es `null`. `model_version` sigue sin usarse (reservada a modelos ML).
- **Decimales como `float`:** `_signal_to_dict` serializa precios y `confidence` con `float(...)`; el front los tipa como `number`.

## Tests

- `tests/bots/test_bot_entity.py` — 22 tests (máquina de estados, is_active, risk_params)
- `tests/bots/test_update_bot_status_service.py` — 16 tests (transiciones, timestamps, repo.commit); desde 2026-10-27 el servicio recibe `history_repo` (mock) y desde 2026-11-27 `check_live_wallet` (lambda que devuelve ok); los bloqueos de la billetera aún no tienen tests
- `tests/bots/test_generate_signal_service.py` — 17 tests (validaciones, dirección, campos); el 2026-10-19 se ajustó la llamada esperada a `analyze` (`risk_pct`, `as_of`); el 2026-12-09 la prueba de dirección pasa a `test_short_strategy_gives_sell` (estrategia en corto → `sell`, en vez de inferirlo de entry < SL)
- `tests/bots/test_signal_subscription_services.py` — 14 tests (listado público, `is_mine`/`is_subscribed`/conteo, privado → 404, propio, Telegram, idempotencia, dejar de seguir tras apagar)
- `tests/bots/test_generate_signal_shared_hook.py` — 7 tests (`notify_subscribers` solo con agente compartido y BUY/SELL aprobada, después del commit; fallo tragado); la SELL de prueba lleva `direction="short"` desde el 2026-12-09
- `tests/bots/test_shared_signal_notifier.py` — 10 tests del notificador de [M9](M09-ALERTS.md)
- Total del alcance original: 55 tests unitarios (+ 31 de señales compartidas). **Fallos conocidos (2026-12-09, ajenos a los cortos):** 2 tests de `tests/bots/test_list_bots_and_signals_pagination.py` fallan por `has_own_capital` en `services/bots/demo_capital.py`. Sin tests de `BOT_SHORT_NEEDS_PERPETUAL`, `Signal.is_short_entry()` ni del `compute_rr_ratio` en espejo. **Huecos:** propiedad, validaciones de `CreateBotService`/`UpdateBotService`, `execution_mode_rules`, decisión de ejecución, pendientes, ciclo del scheduler, rutas REST, hooks de alertas y de Telegram, historial del agente (eventos y `SqlAlchemyBotHistoryRepository` contra MySQL).

## Riesgos

- **Automático en un agente real** envía órdenes reales sin una persona en medio. Desde el 2026-10-26 no hay variable de entorno que lo apague: el freno es que solo el super admin lo activa (con confirmación) y el kill switch `TRADING_ENABLED` ([M8](M08-ORDERS-EXECUTION.md)).
- **Agente demo con capital fijo:** su capital del 1 % es el monto inicial; las ganancias o pérdidas simuladas no lo cambian (las órdenes paper no escriben balances). El resultado se ve en Rendimiento.
- Coste de la IA: cada agente automático hace un análisis por vela cerrada; lo acotan el timeframe mínimo y el tope diario por usuario.
- Una señal manual ("Analizar ahora") se sigue generando con la última vela, aunque no esté cerrada.
- **Señales compartidas:** el envío a los suscriptores es síncrono (un `sendMessage` por persona, timeout 10 s) dentro del request de "Analizar ahora" o del ciclo del scheduler; con muchos suscriptores o Telegram lento, tarda. Si crece, pasarlo a una cola. Una señal compartida es información, no una recomendación personalizada: el texto lo dice, pero conviene revisarlo con quien lleve lo legal.

## Historial

- **2026-03** — Módulo completado: CRUD de bots con máquina de estados, `GenerateSignalService`, UI `/bots` y `/admin/bots`, 55 tests.
- **Posterior** — Hook post-commit de alertas ([M9](M09-ALERTS.md)).
- **2026-10-08** — API headless (/api), páginas migradas a React (frontend/).
- **2026-10-08** — **Agentes:** los bots pasan a llamarse agentes en la UI y son el punto de entrada (dashboard, asistente, detalle). Nombre (`bots.name`), propiedad en todas las rutas, validaciones de creación, regla del 1 % en el backend, `?mine=true`. La página "Agente de IA" se integra como "Analizar ahora".
- **2026-10-10** — Perpetuos TradFi bloqueados en live; `?symbol_id=` en `/agents/new`; seed `bots` con dos agentes demo.
- **2026-10-19** — Cada señal guarda servicio, modelo y latencia de la IA (`signals.llm_*`); sección "Consulta a la IA" en `signal-detail-sheet.tsx` (`llmProviderLabel`, `formatLatency` en `bots-labels.ts`).
- **2026-10-19** — Auditoría de seguridad: el agente pasa su `effective_risk_pct` a la IA; cambiar a live exige cuenta live (`BOT_MODE_ACCOUNT_MISMATCH`); rate limit en `POST /signals/generate`; `owner_scope` movido a `role_guard`.
- **2026-10-19** — **Modo de ejecución** Manual / Con aprobación / Automático (`bots.execution_mode`, `approval_ttl_minutes`), decisión por señal (`signals.decision_*`, `expires_at`, `candle_ts` UNIQUE; migración `f51e2dad9c13`), señales automáticas por vela cerrada en el scheduler, `GET /api/signals/pending`, aviso por Telegram en Con aprobación, UI (selector, badges, Aprobar/Descartar, tarjeta del dashboard).
- **2026-10-19** — Campo **Minutos para aprobar** (`ApprovalTtlField`) en la tarjeta del modo de ejecución (solo en Con aprobación). El ciclo de ejecución del scheduler suma la reconciliación de órdenes de [M8](M08-ORDERS-EXECUTION.md) antes de proteger posiciones.
- **2026-10-19** — Pestaña **Mercado** en el detalle del agente (`AgentMarketTab`: velas + indicadores de su símbolo/timeframe) con **Actualizar datos** (`SyncBotMarketDataService` → `POST /api/bots/{id}/market/sync`, reutiliza `FetchCandlesService` y `CalculateFeaturesService`). El agente concentra todo lo suyo: el menú del usuario pierde Órdenes, Símbolos, Velas e Indicadores, y el admin pierde Descargar velas y Calcular indicadores. El grupo admin "Operación" pasa a **Supervisión** con nombres que dicen el alcance (Todos los agentes, Todas las cuentas, Gestionar estrategias, Todas las órdenes, Todas las alertas) para no confundirlos con Mis agentes / Mis cuentas.
- **2026-10-20** — Fila **Precio** en `AgentCard` (`AgentPrice` + `useSymbolSnapshot`, movido desde el dashboard): último cierre, variación y régimen del mercado de cada agente, en el inicio.
- **2026-10-20** — Se retira la página "Mis agentes" (`pages/agents.tsx`): el inicio lista todos los agentes con el filtro por estado; `/agents` redirige a `/dashboard`.
- **2026-10-20** — Todos los agentes: columna **Dueño** (nombre y correo) y filtro por dueño.
- **2026-10-20** — **Señales compartidas por Telegram**: `bots.share_signals` + tabla `signal_subscriptions` (migración `c4a7ce763b72`), `GET /api/bots/shared`, `POST`/`DELETE /api/bots/{id}/subscription` (idempotentes; exigen Telegram; no se sigue un agente propio; privados → 404), hook `notify_subscribers` en `GenerateSignalService` → `SharedSignalNotifier` ([M9](M09-ALERTS.md)). Al apagar se conservan las suscripciones y deja de enviarse. UI: tarjeta **Compartir señales** en Configuración y sección **Agentes que comparten sus señales** en Track record. 31 tests nuevos.
- **2026-10-20** — **Paginación en el servidor** (Fase 4): `GET /api/bots` y `GET /api/signals` aceptan `page`/`page_size` opt-in (sin `page`, misma lista que antes); `GET /api/bots` suma los filtros `status`, `mode` y `user_id` (dueño, solo admin). `BotRepository.search/count` (`BotCriteria`), `SignalRepository.count_by_bot` y `offset` en `list_by_bot`; `ListBotsService.list_page`, `ListSignalsService.list_page` (contrato `Page`/`PageRequest` en `app/common/contracts/pagination.py`). Front: Todos los agentes y las pestañas Señales y Órdenes del agente piden página a página (`DataTable` con `pagination` + `useServerPagination`). La miga del detalle abierto por un admin desde Supervisión pasa a "Administración › Todos los agentes › <agente>". Tests: `tests/bots/test_list_bots_and_signals_pagination.py`, `tests/common/test_pagination.py`.
- **2026-10-20** — Pestaña **Mercado**: gráfico de precio de cierre (`market/components/price-line-chart.tsx`, SVG propio sin librerías, tipo `PriceLevel` en `market/lib/price-chart.ts`) con las líneas Entrada / SL / TP de la posición abierta; tooltip con apertura, máximo y mínimo; accesible con teclado (`role=slider`). La tabla de velas sigue debajo como vista con todos los valores.
- **2026-10-23** — Se retira el grupo **Supervisión** del menú: fuera "Todos los agentes" (`/#/admin/agents`, `pages/admin-agents.tsx`, `BotActionsMenu`, `listBotsPage`/`useBotsPageQuery`) y la redirección `/#/admin/bots`. Los agentes se revisan en su detalle; el staff llega a los de otros desde Administración → Fondo → **Agentes del fondo**, y la miga del detalle dice "Administración › Agentes del fondo". `GET /api/bots` (paginado y filtros) sigue igual en el backend.
- **2026-10-26** — **Live = mismo exchange que la cuenta:** `CreateBotService` y `UpdateBotService` (al pasar a live) devuelven `BOT_EXCHANGE_ACCOUNT_MISMATCH` (422) si el símbolo es de otro exchange que la cuenta. El asistente solo ofrece las cuentas live del exchange del símbolo y explica las ocultas. Respaldo en [M8](M08-ORDERS-EXECUTION.md) para los agentes ya creados (`ORDER_EXCHANGE_MISMATCH` en compras live).
- **2026-10-26** — **Perpetuos en live**: fuera `BOT_PERPETUAL_LIVE_NOT_SUPPORTED`; un agente live por perpetuo y cuenta (`BOT_PERPETUAL_LIVE_TAKEN`); el tamaño de la posición no supera el capital (1x); el asistente ya no oculta las cuentas live y avisa de la billetera de Futuros.
- **2026-10-26** — **Solo Binance** ([M2](M02-MARKET-DATA.md)): se quitan `BOT_EXCHANGE_ACCOUNT_MISMATCH` y el filtro de cuentas live por exchange del asistente; el buscador de símbolos busca por símbolo y clase de activo (ya no por exchange).
- **2026-12-01** — **Tres líneas de agentes y fondo dentro del agente:** nuevo tipo **sandbox** (`mode = sandbox`, testnet de Binance con monto propio, página **Agentes sandbox** `/#/sandbox-agents`, asistente `?mode=sandbox`), conviviendo con reales y demo; fuera `LIVE_USE_SANDBOX` (claves aparte `BINANCE_TESTNET_*`). Migración de los CHECK `chk_bots_mode` y `chk_accounts_mode`. Pestaña **Fondo** en el detalle de los reales (abrir al fondo, asignar, liquidar) con aviso **Sin dinero asignado**; `AGENT_NO_FUND_CAPITAL` apunta a esa pestaña. Telegram y correo dicen Real / Sandbox (testnet) / Demo.
- **2026-11-27** — **Sin billetera lista no hay agente real:** crear, iniciar o reanudar un agente real exige llaves de Binance en el `.env` y una sincronización que no las rechazó (`BOT_WALLET_NOT_CONFIGURED`, `BOT_WALLET_AUTH_FAILED`, `BOT_WALLET_NOT_VERIFIED`, 409). El asistente avisa en el paso del dinero y no deja continuar.
- **2026-10-26** — **Agentes reales y demo lado a lado:** Inicio lista los reales (billetera de Binance) y la nueva página **Agentes demo** (`/#/demo-agents`) los de dinero simulado. Crear un demo pide solo el monto (`demo_capital`); el backend crea su cuenta de práctica interna. `POST /api/bots` sin `account_id`; `PUT` ya no cambia `mode`; fuera `TRADING_LIVE_AUTO_ENABLED`, `BOT_AUTO_LIVE_DISABLED` y `BOT_MODE_ACCOUNT_MISMATCH`. Etiquetas Real / Demo en la UI.
- **2026-10-27** — **Historial del agente:** los servicios guardan en `audit_logs` quién creó, editó (antes → después), inició, pausó o detuvo cada agente, en el mismo commit; también el sistema (drawdown máximo → `error`; dueño desactivado → `paused`). `GET /api/bots/{id}/history` y pestaña **Historial** en el detalle. Reemplaza la trazabilidad que antes solo daba la auditoría HTTP, que ya no guarda consultas ([M1](M01-AUTH.md)).
- **2026-11-26** — Señales compartidas también por correo ([M12](M12-NOTIFICATIONS.md)): seguir un agente ya no exige Telegram si el correo está activo (`SUBSCRIPTION_NO_CHANNEL` 503 sin ningún canal); `SharedAgentsSection` usa `email_notifications` / `telegram_available` de `GET /users/me`.
- **2026-12-09** — **Señales en corto:** el diagnóstico de ese día ([M6](M06-AI-AGENT.md#gotchas-críticos)) mostró 87 señales y 0 aprobadas en un mercado en caída (BTC −33 %) con estrategias que solo compraban. `GenerateSignalService` toma la acción de `result.direction` (largo → buy, corto → sell) en vez de inferirla de entry vs SL; `Signal.is_short_entry()` y `compute_rr_ratio` en espejo; `CreateBotService` exige perpetuo para una estrategia en corto (`BOT_SHORT_NEEDS_PERPETUAL`) y que el conjunto calcule `atr_14`/`bb_mid` si los piden los niveles. Front: "Venta en corto" (`signalActionLabel`, `SignalActionBadge` con entrada y SL), motivo `LEVELS_UNAVAILABLE`, badge "Venta en corto · perpetuos" en el asistente, `isFeatureSetCompatible` con ATR/banda media y el aviso de perpetuos ya no dice "solo comprando". Telegram y correo: "Venta en corto por aprobar" / "Venta en corto" (`action_key` en `alerts/channels/telegram_messages.py`); `SIGNAL_NO_POSITION` dice "no tiene una posición que cerrar".
- **2026-12-09** — **Cada tipo de agente con su página:** los reales salen de Inicio a `/#/live-agents` (**Agentes reales** en el menú, todos los roles, con la tarjeta Señales por aprobar); `AGENT_LIST_CRUMBS.live` y los redirects de `/agents`, `/bots` y `/agent` apuntan ahí. Inicio pasa a ser un resumen ([M1](M01-AUTH.md)).
- **2026-12-09** — **Rutas propias por tipo:** asistente y detalle pasan a `/{live,sandbox,demo}-agents/new` y `/{live,sandbox,demo}-agents/:id` (`AGENT_ROUTES`); las páginas reciben `mode` de la ruta. `/agents/new?mode=` y `/agents/:id` quedan como redirecciones (este último por los links de Telegram del backend).
- **2026-12-09** — **Toda acción nombra el tipo de agente, también el real:** `Crear agente real`, `Nuevo agente real`, `Crea tu primer agente real`, `Detener agente real` y toasts `Agente real creado/iniciado/pausado/detenido` (sandbox y demo igual), con `agentNoun` / `agentNounTitle` de `lib/bots-labels.ts`. También las acciones del fondo sobre el agente (`Agente real abierto al fondo`, `Asignar dinero al agente real`).
