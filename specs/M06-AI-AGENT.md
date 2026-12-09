# Módulo 6 — AI Agent / Models (Agente de IA) ✅ COMPLETO

← [Índice de módulos](_ROOT.md)

## Ficha

| Campo | Valor |
|---|---|
| Estado | ✅ Completo |
| Avance (alcance original) | 100 % — 13/13 entregables (+ 4 de la auditoría de 2026-10-19 + recomendaciones de mercados, 2026-11-26 + niveles en Python y veto de la IA, 2026-12-09) |
| Madurez (estimada) | 81 % — ver [Avance](#avance) |
| Tablas | `models`, `model_runs`, `market_recommendations` (R/W); `strategies`, `accounts`, `account_balances`, `candles` (últimas 20 velas), `candle_features`, `symbols`, `timeframes` (R) |
| Depende de | [M2](M02-MARKET-DATA.md), [M3](M03-FEATURE-ENGINEERING.md), [M4](M04-ACCOUNTS-PORTFOLIO.md), [M5](M05-STRATEGIES.md) |
| Lo usan | [M7](M07-BOTS-SIGNALS.md) (`GenerateSignalService` instancia el `AnalyzeService`; también el scheduler para las señales automáticas) · el explorador de [M2](M02-MARKET-DATA.md) (panel de recomendaciones) |
| Prefijo API | `/api/agent`, `/api/models`, `/api/model-runs`, `/api/recommendations` |
| Frontend | Sin módulo propio desde 2026-10-08: se usa desde el detalle de cada agente ([M7](M07-BOTS-SIGNALS.md), "Analizar ahora") y desde Explorar mercados (panel de recomendaciones, en `frontend/src/modules/market`) |
| Última revisión | 2026-12-09 (SL/TP, tamaño y R/R en Python; la IA solo veta; cortos en perpetuos) |

## Descripción

**En palabras simples:** Es el cerebro. Toma todo lo que saben los otros módulos y decide si una operación es buena o mala.

**Qué hace:**
1. Revisa en qué régimen está el mercado (tendencia alcista, bajista o lateral) — si no coincide con la estrategia, cancela
2. Valida que se cumplan todas las reglas de la estrategia — si falta una, cancela
3. **Python calcula la operación** (desde 2026-12-09): entrada = último cierre; stop loss y take profit a la distancia en ATRs que fija la estrategia ([M5](M05-STRATEGIES.md), `trade_levels.py`, la misma función del backtest), en largo o en **corto** (solo perpetuos); tamaño = `Capital × risk_pct / |entrada − SL|` con `risk_pct` nunca mayor al 1 % y sin pasar del capital (1x). Si el riesgo/beneficio no llega a 2:1 (configurable), cancela **sin llamar a la IA**
4. **La IA solo puede vetar:** recibe la operación ya calculada, los indicadores y las últimas 20 velas, y responde aprobar o rechazar con su razonamiento. Aprueba por defecto; rechaza solo si ve una de 5 señales de alarma concretas. No propone precios (si los manda, se ignoran)
5. Da un veredicto final: **APROBADA** o **RECHAZADA**, con todos los detalles de la operación y su dirección (largo o corto)

**Recomendaciones de mercados (2026-11-26):** además, la IA sugiere **en qué mercados crear un agente y con qué estrategia**. Recibe el ranking del explorador ([M2](M02-MARKET-DATA.md)) con sus datos de 24 h y las estrategias disponibles ([M5](M05-STRATEGIES.md)), y devuelve de 3 a 5 recomendaciones con razonamiento y riesgos. Python descarta las que no cumplen las reglas (estrategia inexistente o de otro régimen, un mercado bajista de spot o una estrategia en corto sobre spot) y guarda el resultado con su historial. Desde el 2026-12-09 los perpetuos bajistas son candidatos válidos con estrategias en corto.

**Tecnología:** Usa un **pool de servicios LLM** que se van rotando (hoy Groq, Gemini de Google AI Studio y Nemotron 3 Ultra en Ollama Cloud). Cada análisis lo atiende el servicio al que le toca el turno; si falla, se prueba el siguiente en la misma petición. Los servicios y su orden se configuran con `LLM_SERVICES`.

## Páginas

Hash routing: la URL real es `/#/<ruta>`.

**Páginas — Usuario (cualquier usuario autenticado):**
- No tiene página propia. La antigua `/#/agent` (análisis puntual sin bot) redirige al inicio (`/#/dashboard`): el análisis se lanza con **Analizar ahora** en el detalle de cada agente ([M7](M07-BOTS-SIGNALS.md)), que llama a `POST /api/signals/generate` y guarda el resultado como señal. En la UI el LLM se nombra "la IA" ("agente" es el bot).
- `/#/market/explorer` — panel **Recomendaciones de la IA** encima del ranking: la última recomendación (resumen + tarjetas con mercado, estrategia y timeframe, confianza, razonamiento y riesgos), en solo lectura.

**Páginas — Administrador (solo admin):**
- No hay página admin específica en este módulo; la gestión de modelos ML se hace vía API
- En el panel de recomendaciones, el super admin ve **Pedir recomendaciones** (usa el filtro de clase de activo de la página) y **Crear agente real** en cada tarjeta (`/#/live-agents/new?symbol_id=…&strategy_id=…`)

## Entregables

Tablas: `models`, `model_runs` (predictions → Module 7, requiere bot_id)

Entregables:
- ✅ Pool de servicios LLM (Groq, Gemini, Ollama Cloud) con rotación round-robin y failover — reemplaza el multi-provider de `LLM_PROVIDER` (2026-10-19)
- ✅ LLMClientFactory: arma el pool según `LLM_SERVICES` (omite servicios sin API key)
- ✅ Un cliente por servicio con el SDK oficial de cada proveedor: `GroqLLMClient` (`groq`), `GeminiLLMClient` (`google-genai`), `OllamaLLMClient` (`ollama`); con `timeout` y sin reintentos del SDK
- ✅ RotatingLLMClient: turno compartido por proceso + failover al siguiente servicio
- ✅ Prompt Maestro con 4 fases (desde 2026-12-09: régimen → reglas → niveles/tamaño/R/R en Python → veto del LLM; antes el LLM proponía entry/SL/TP)
- ✅ Fórmula de posición en Python: Capital × risk_pct / |entry − SL|
- ✅ Filtro R/R configurable (AGENT_MIN_RR_RATIO, default 2.0)
- ✅ AGENT_MASTER_PROMPT configurable en settings (con default robusto)
- ✅ CRUD modelos ML (tabla `models`): list, get, create, update
- ✅ CRUD model_runs (tabla `model_runs`): list, create, finish
- ✅ `POST /api/agent/analyze` — Prompt Maestro completo
- ✅ Web UI: análisis desde el detalle de cada agente ("Analizar ahora"); la página `/#/agent` se retiró el 2026-10-08
- ✅ Cada análisis registra qué servicio y modelo respondieron y cuánto tardó (`LLMCompletion` → `AnalysisResult.llm_*` → columnas `signals.llm_*`) (2026-10-19)
- ✅ Tests unitarios con el LLM 100 % mockeado, sin llamadas reales (20 originales; 24 desde 2026-12-09)
- ✅ (2026-10-19) **Propiedad de la cuenta** en `POST /api/agent/analyze` (`owner_id`; cuenta ajena → `AGENT_ACCOUNT_NOT_FOUND`)
- ✅ (2026-10-19) **Rate limit por usuario** (`AGENT_ANALYSES_PER_MINUTE`) en `/api/agent/analyze` y `/api/signals/generate`
- ✅ (2026-10-19) **Validación de la salida del LLM**: JSON estricto, `confidence` en [0, 1]. (`INCONSISTENT_LEVELS`, `ENTRY_TOO_FAR` y los precios finitos y > 0 se retiraron el 2026-12-09: el LLM ya no pone precios)
- ✅ (2026-10-19) Parámetros `risk_pct` (acotado al 1 %) y `as_of` (analizar una vela concreta); tamaño de posición y R/R en `Decimal`
- ✅ (2026-12-09) **Niveles en Python y veto de la IA:** `compute_levels` de [M5](M05-STRATEGIES.md) (largo y corto), R/R antes del LLM (`RR_RATIO_TOO_LOW` sin llamada), `LEVELS_UNAVAILABLE`, prompt por defecto de "gestor de riesgo que veta" con 5 señales de alarma y las últimas 20 velas en el mensaje, `AnalysisResult.direction`, `AGENT_SHORT_NEEDS_PERPETUAL`; fuera `AGENT_MAX_ENTRY_ATR_DISTANCE`, `AGENT_LLM_MISSING_PRICES` y `AGENT_INVALID_PRICE_RISK`
- ✅ (2026-11-26) **Recomendaciones de mercados:** tabla `market_recommendations` (migración `20c09f2944b4`), `GenerateMarketRecommendationsService` con filtro determinista, `GET /api/recommendations/markets/latest`, `POST /api/recommendations/markets` (super admin, `MARKET_RECOMMENDATIONS_PER_MINUTE`), panel en Explorar mercados y `?strategy_id=` en el asistente de agentes

## Decisiones de diseño

| Decisión | Motivo | Alternativa descartada |
|---|---|---|
| Prompt Maestro en **4 fases** (2026-12-09): régimen → reglas → **niveles, tamaño y R/R en Python** → **veto del LLM**. Las tres primeras son deterministas | Todo lo que mueve dinero es reproducible y auditable; el LLM solo aporta una lectura del contexto que las reglas no ven | Régimen → reglas → LLM propone entry/SL/TP → R/R (esquema hasta el 2026-12-08) · dejar que el LLM decida todo |
| **Entrada, SL y TP los calcula Python** con `compute_levels` de [M5](M05-STRATEGIES.md) (entrada = último cierre; SL/TP en ATRs de la estrategia o TP en la banda media); el tamaño también: `Capital × risk_pct / \|entry − SL\|`, recortado a `capital / entry` (1x) | El LLM inventaba niveles (de ahí `ENTRY_TOO_FAR` e `INCONSISTENT_LEVELS`) y el backtest no podía medir lo que operaba el agente. Con la misma función, backtest y agente operan igual | El LLM propone entry/SL/TP (anterior) · el LLM calcula el tamaño |
| **R/R antes del LLM:** si `rr_ratio < AGENT_MIN_RR_RATIO` → `REJECTED` / `RR_RATIO_TOO_LOW` **sin llamar al LLM**; sin niveles (sin ATR, `bb_mid` del lado de la pérdida) → `LEVELS_UNAVAILABLE` | Una operación que no cumple el 2:1 no merece una llamada de pago | Consultar al LLM igual |
| **El LLM solo veta** (`{decision, reasoning, confidence}`); los precios que devuelva se ignoran. Prompt por defecto de "gestor de riesgo": aprobar por defecto y rechazar solo ante 5 señales concretas (vela de agotamiento en contra en las 3 últimas, a menos de 0,5 ATR del máximo/mínimo de 20 velas en la dirección de la operación, divergencia de RSI, volumen > 3x en contra, stop dentro del ruido); nunca por "indicadores mixtos" o cautela genérica | El diagnóstico del 2026-12-09 mostró un sistema que no operaba nunca; un veto sin criterio concreto rechazaría por miedo, que es el sesgo que la app quiere quitar. La incertidumbre ya la cubren el stop y el 1 % | Pedir al LLM una decisión libre · quitar el LLM |
| El LLM recibe la operación calculada (dirección, niveles con su distancia en ATRs, R/R, tamaño), los indicadores del conjunto y las **últimas 20 velas** (OHLC, rango en ATRs, distancia al máximo y mínimo de 20 velas en ATRs) | Las 5 señales de alarma se ven en las velas recientes, no en un solo snapshot de indicadores | Solo la vela de la señal (anterior) |
| **Dirección de la estrategia** (`strategy.direction`, [M5](M05-STRATEGIES.md)): corto solo en perpetuos (`AGENT_SHORT_NEEDS_PERPETUAL`, 422); `AnalysisResult.direction` llega a [M7](M07-BOTS-SIGNALS.md), que pone la acción | En spot no se vende lo que no se tiene; la dirección ya no se adivina de la posición del SL | Inferir buy/sell de entry vs SL (anterior) |
| El conjunto de indicadores debe cubrir las reglas **y** `level_feature_keys` (`atr_14`, y `bb_mid` si el TP es la banda media); si no, `AGENT_FEATURE_SET_INCOMPATIBLE` | Sin ATR no hay SL/TP: todas las operaciones se rechazarían en silencio | Rechazar con `LEVELS_UNAVAILABLE` cada vez |
| **Pool de servicios con rotación round-robin + failover** (`RotatingLLMClient`), con Groq, Gemini y Ollama Cloud | Reparte la carga entre capas gratuitas/baratas y sus rate limits; si un servicio cae o devuelve 429 el análisis no falla | Un solo proveedor con `LLM_PROVIDER` (esquema anterior, retirado el 2026-10-19) |
| **SDK oficial por proveedor** (`groq`, `google-genai`, `ollama`), un `LLMClient` por servicio, registrado en el catálogo `LLM_SERVICE_CATALOG` (`client_cls`) | Cada SDK usa la API nativa: Gemini recibe el prompt como `system_instruction`, Ollama separa el razonamiento (`message.thinking`) del JSON; sin depender de capas de compatibilidad con OpenAI | Un único `OpenAICompatibleClient` con `base_url` por servicio (se usó al inicio del pool; retirado el 2026-10-19 junto con el paquete `openai`) |
| Turno de rotación **a nivel de proceso** (contador de módulo con `threading.Lock`) | El cliente se crea por request y lo comparten endpoints sync (threadpool) y scheduler | Turno en la instancia (siempre empezaría por el primero) |
| Pool por defecto `groq,gemini,ollama`; sin Cerebras ni OpenRouter | Cerebras dejó de tener capa gratuita; la de OpenRouter es muy limitada (~50 peticiones/día sin créditos) y `openrouter/free` cambia de modelo en cada llamada | Mantenerlos en el pool |
| `GEMINI_MODEL=gemini-3.5-flash-lite` por defecto | Cuota gratuita suficiente (15 RPM, 250K tokens de entrada/min, 500 peticiones/día) y razona mejor que 3.1 Flash-Lite; con Groq alternando cubre ~1000 análisis/día | `gemini-3.6-flash` (poca cuota gratis), `gemini-3-flash-preview` (lo puede retirar Google), Gemma 4 31B (razona peor) |
| Ollama Cloud con `nemotron-3-ultra`, de último en la rotación | Es el modelo gratuito más capaz de su catálogo (47.7 en el índice de Artificial Analysis frente a 36.0 de Nemotron 3 Super y 33.3 de gpt-oss-120b); va de último porque la capa gratuita es la más limitada (1 petición a la vez, cuota mensual por tiempo de GPU) | `nemotron-3-super` (gasta 4–5× menos cuota pero razona peor), `gpt-oss:120b` |
| `LLM_TIMEOUT_SECONDS` por defecto 60 (antes 30) | `nemotron-3-ultra` (550B, razona antes de responder) puede pasar de 30 s; con 30 caducaría siempre y gastaría cuota sin respuesta | Timeout por servicio (más configuración) |
| `LLM_MAX_TOKENS` por defecto 4096 (antes 1024) | En Gemini 3 los tokens de razonamiento cuentan contra `max_tokens`; con 1024 el JSON puede llegar vacío o cortado | Desactivar el razonamiento por servicio (requiere parámetros propios de Gemini) |
| `max_retries=0` en el SDK + `LLM_TIMEOUT_SECONDS` (30 s) | El failover sustituye a los reintentos: ante un 429 se pasa al siguiente servicio en vez de esperar | Reintentos del SDK con backoff |
| `complete()` devuelve un `LLMCompletion` (texto + `provider`, `model`, `latency_ms`, `failed_providers`), no un `str` | El servicio/modelo que respondió solo lo conoce el pool; así llega al `AnalysisResult` sin estado compartido en el cliente | Atributo `last_call` en el cliente (estado mutable) o medir solo en `AnalyzeService` (no sabría quién respondió) |
| La latencia guardada es la de la **consulta completa** (incluye los servicios que fallaron antes); los que fallaron van en `failed_providers` | Es lo que esperó el usuario; con `failed_providers` se distingue un servicio lento de un failover | Solo la latencia del servicio que respondió |
| `LLMClientFactory.create(settings)` se llama **por request** | Respeta cambios de configuración en caliente (el turno de rotación no se pierde: vive en el módulo) | Cliente singleton al arrancar |
| Ratio R/R mínimo configurable (`AGENT_MIN_RR_RATIO`, 2.0 por defecto) | Cada despliegue ajusta su umbral sin tocar código | Constante en el código |
| `risk_pct` del análisis = el del **agente** si se pasa ([M7](M07-BOTS-SIGNALS.md) pasa `effective_risk_pct`), si no el de la estrategia; siempre acotado a (0, 1 %] (`_effective_risk_pct`; inválido, NaN o ≤ 0 → 1 %) | Regla del 1 % aplicada en el servidor aunque la estrategia o el agente digan otra cosa | Usar siempre el de la estrategia (antes) |
| ~~**Coherencia de niveles** tras el LLM (`INCONSISTENT_LEVELS`) y **entrada cerca del precio** (`ENTRY_TOO_FAR`, `AGENT_MAX_ENTRY_ATR_DISTANCE`)~~ **Retiradas el 2026-12-09**: los niveles los calcula Python y siempre son coherentes. Los códigos quedan solo como etiquetas en el front para las señales viejas | Ya no hay precios del LLM que validar | Mantenerlas como código muerto |
| `LEVELS_UNAVAILABLE`, `RR_RATIO_TOO_LOW` y `LLM_REJECTED` son resultados de negocio (200 + `REJECTED`), no errores HTTP | Igual que régimen y reglas; la señal queda guardada | 4xx |
| **JSON estricto:** `json.loads(parse_constant=...)` rechaza `NaN`/`Infinity`; la respuesta debe ser un objeto con `decision`; `confidence` fuera de [0, 1] → `null`; `reasoning` ≤ 1000 caracteres | Una respuesta mal formada no debe pasar por una aprobación | Aceptar lo que devuelva `json.loads` |
| Tamaño de posición y R/R calculados con `Decimal` (se devuelven como `float`) | Sin errores de coma flotante en la fórmula del riesgo | `float` en todo el cálculo |
| Cuenta ajena → `AGENT_ACCOUNT_NOT_FOUND` (404), igual que una inexistente | No revela saldos ni qué cuentas existen | 403 |
| Rate limit **por usuario** (`user:<id>`, en memoria) en las dos rutas que llaman al LLM | Cada análisis es una llamada de pago; el scheduler no pasa por las rutas y tiene su propio tope diario ([M7](M07-BOTS-SIGNALS.md)) | Por IP (se comparte detrás de un NAT) |
| Parámetro `as_of`: analiza la vela (y sus features) con `ts ≤ as_of` | El scheduler decide con la última vela **cerrada**, no con la que está en formación | Analizar siempre la última |
| `AGENT_MASTER_PROMPT` configurable por variable de entorno, con un valor por defecto robusto | Iterar el prompt sin redeploy | Prompt embebido |
| `POST /api/agent/analyze` devuelve **200 siempre** (APROBADA o RECHAZADA) | Un rechazo es un resultado de negocio válido, no un error HTTP | 4xx para rechazos |
| `regime_required = null` acepta cualquier régimen | Estrategias agnósticas al régimen | Régimen siempre obligatorio |
| La respuesta del LLM se parsea tolerando que venga envuelta en un bloque de código markdown; un fallo de parseo se registra | Los modelos suelen envolver el JSON en markdown | Exigir JSON puro |
| Tests con el LLM **100 % mockeado** | Rápidos, deterministas y sin coste ni red | Llamadas reales en CI |
| `predictions` diferida a [M7](M07-BOTS-SIGNALS.md) | Requiere `bot_id` | Predicciones sin bot |
| **Recomendaciones de mercados en M6**, no en M2 | Necesitan el explorador (M2), las estrategias (M5) y el pool LLM (M6): en `market` la dependencia iría al revés del orden de módulos | Servicio en `app/modules/market` importando `agent` |
| La IA **solo elige entre lo válido**: candidatos = mercados con datos, alcistas o laterales, y **bajistas solo si son perpetuos** (desde 2026-12-09; máx. 30); estrategias = la versión más alta de cada nombre, coherente y con dirección válida (incluye las de corto). Después un **filtro determinista** (`_fits`) descarta toda recomendación con símbolo fuera de la lista, estrategia inexistente, régimen que no encaja (`up` → `trend_up`, `down` → `trend_down`, `sideways` → `sideways`; `null` sirve en alcista y lateral, no para comprar en bajista) o **un corto sobre spot**, repetidas y sin razonamiento | Igual que en el Prompt Maestro: el LLM propone, Python decide qué es válido. Evita símbolos inventados y cortos donde no se pueden abrir | Confiar en la lista que devuelva el LLM · excluir todo lo bajista (hasta el 2026-12-08, cuando la app solo compraba) |
| **Historial en tabla** (`market_recommendations`) con `market_snapshot` (los datos que vio la IA) y el servicio/modelo que respondió | Todos ven la misma recomendación, sobrevive reinicios y se puede auditar por qué recomendó algo | Solo en memoria (por proceso, se pierde al reiniciar) |
| Pedir recomendaciones: **solo super admin** + rate limit por usuario (`MARKET_RECOMMENDATIONS_PER_MINUTE`, 2/min); leer: cualquier usuario autenticado | Cada pedido es una llamada de pago con todo el ranking; crear agentes ya es acción del super admin | Todo el staff · sin límite |
| `GET .../latest` responde `{recommendation: {...} \| null}` | `send()` convierte un `data` `None` en `[]`; el envoltorio deja un `null` explícito para "aún no hay" | Devolver `[]` y que el front lo interprete |
| Parser genérico `llm/json_response.py` (`parse_json_object`); `AnalyzeService` conserva el suyo | Reutilizable sin tocar la firma ni el comportamiento de `AnalyzeService`, del que depende [M7](M07-BOTS-SIGNALS.md) | Refactorizar `AnalyzeService` en el mismo cambio |
| `confidence` inválida o fuera de [0, 1] → `null`, **no** descarta la recomendación | Un número mal formado no invalida el razonamiento; el mismo criterio que en el análisis | Descartarla |

## Avance

| Métrica | Valor | Evidencia |
|---|---|---|
| Alcance original | **100 %** (13/13) | Multi-provider, 4 fases, fórmula de posición, filtro R/R, CRUD de modelos/runs, endpoint y UI |
| Madurez | **≈ 81 %** | Funcionalidad 85 · Tests 70 · Seguridad 90 · Operación 80 |

- **Funcionalidad (85):** `models` / `model_runs` son un registro (CRUD); **no hay entrenamiento ni inferencia ML** y `predictions` no se usa. Desde el 2026-12-09 los niveles son deterministas y comparables con el backtest, pero el criterio de veto del LLM **no se ha medido** con señales reales (ninguna señal llegó al LLM en el diagnóstico de ese día).
- **Tests (70):** 24 tests de `AnalyzeService` con LLM mockeado (desde 2026-12-09 cubren R/R sin LLM, precios del LLM ignorados, corto en spot y en perpetuo, y que el LLM recibe la operación calculada); `GenerateMarketRecommendationsService` solo se probó a mano con un LLM simulado (2026-11-26), sin archivo de tests; sin tests de JSON estricto, propiedad, tope de `risk_pct`, `LEVELS_UNAVAILABLE`, `LLMClientFactory`, `RotatingLLMClient`, clientes o REST.
- **Seguridad (90):** las API keys (`GROQ_API_KEY`, `GEMINI_API_KEY`, `OLLAMA_API_KEY`) solo por entorno; `POST /api/agent/analyze` comprueba que la cuenta sea del usuario (antes exponía el saldo de cuentas ajenas); rate limit por usuario; desde el 2026-12-09 ningún precio del LLM llega al cálculo de la posición. El rate limit vive en memoria (por proceso).
- **Operación (80):** pool con rotación, *failover* entre servicios y *timeout* por llamada; log de arranque con los servicios activos; umbrales configurables (`AGENT_MIN_RR_RATIO`, `AGENT_ANALYSES_PER_MINUTE`). Sin *circuit breaker* (un servicio caído se sigue probando en su turno) ni métricas por servicio.

## Posibles mejoras

| Prioridad | Mejora | Esfuerzo |
|---|---|---|
| Alta | Medir el veto de la IA con señales reales: % de `LLM_REJECTED` sobre las que pasan régimen, reglas y R/R, y qué señal de alarma cita; si veta casi todo o casi nada, ajustar el prompt | S |
| Alta | Tests de `NaN`/`Infinity` y `confidence` en la respuesta del LLM, de `LEVELS_UNAVAILABLE` (sin ATR, `bb_mid` del lado equivocado), del tope del tamaño a 1x, de la propiedad de la cuenta y del tope de `risk_pct` | S |
| Alta | Tests de `GenerateMarketRecommendationsService`: candidatos (bajistas solo perpetuos, tope 30), estrategias (versión más alta, dirección válida), filtro determinista (`_fits`: corto solo en perpetuos, régimen `null` en bajista), `RECOMMENDATION_EMPTY`, errores del LLM y commit/rollback | S |
| Baja | Historial de recomendaciones en la UI (hoy solo la última; la tabla guarda todas) y comparar qué pasó después con los mercados recomendados | S |
| Alta | Persistir cada análisis (prompt, respuesta, versión del modelo) para auditoría y para medir el edge; la tabla `predictions` existe y no se usa | M |
| Media | *Circuit breaker* en el pool: sacar temporalmente un servicio tras N fallos seguidos (hoy se reintenta en cada turno y suma su *timeout*) | S |
| Media | Métricas por servicio (latencia media, tasa de fallos) a partir de `signals.llm_*` y `reasons.llm.failed_providers` | S |
| Media | Cachear el análisis por `(símbolo, timeframe, vela, estrategia)` para no repetir llamadas dentro de la misma vela (las automáticas ya son una por vela; "Analizar ahora" no) | S |
| Media | Rate limit compartido entre procesos (Redis): hoy cada worker cuenta por separado | S |
| Media | Tests de `LLMClientFactory`, `RotatingLLMClient` (rotación y failover con clientes mock), los tres clientes (SDK mockeado) y rutas REST | M |
| Baja | UI admin para `models` / `model_runs` (hoy solo API) | S |
| Baja | Prompts versionados por estrategia | M |

## Fuera de alcance y pendientes conocidos

- Entrenamiento/inferencia de modelos ML (`xgboost`/`lightgbm`/`sklearn`/`nn`): las tablas existen, no el pipeline.
- `predictions` (tabla sin modelo ORM ni servicio).
- UI para gestionar modelos ML (solo API).

## Detalle técnico

### Tablas en BD
| Tabla | Acción | Nota |
|-------|--------|------|
| `models` | WRITE | Modelos ML registrados (xgboost/lightgbm/sklearn/nn) |
| `model_runs` | WRITE | Ejecuciones de entrenamiento con métricas y params |
| `market_recommendations` | WRITE | Recomendaciones de mercados de la IA: `created_by_user_id` (FK `users`, `SET NULL`), `asset_class` (filtro usado, NULL = todas), `summary`, `items` (JSON validado), `market_snapshot` (JSON), `llm_provider` / `llm_model` / `llm_latency_ms`; índice por `created_at` |
| `strategies` | READ | Para resolver estrategia en Prompt Maestro |
| `accounts` | READ | Para obtener capital disponible |
| `account_balances` | READ | Balance más reciente (base_currency) |
| `candles` | READ | Última vela del símbolo/timeframe |
| `candle_features` | READ | Últimas features calculadas del feature_set |
| `symbols` | READ | Para validar symbol_id |
| `timeframes` | READ | Para validar timeframe_id |

### Tablas que NO toca
- `predictions` (requiere bot_id de Módulo 7, diferida a ese módulo)
- `bots`, `signals`, `orders`, `users`, `roles`

### Modelos ORM (`app/modules/agent/infrastructure/`)
| Archivo | Clase ORM | Tabla |
|---------|-----------|-------|
| `ml_model_model.py` | `MLModelORM` | `models` |
| `model_run_model.py` | `ModelRunORM` | `model_runs` |
| `market_recommendation_model.py` | `MarketRecommendationORM` | `market_recommendations` |

Registrados en: `app/extensions/db/models_registry.py`

### Dominio (`app/modules/agent/domain/`)
| Archivo | Contenido |
|---------|-----------|
| `analysis_result.py` | `AnalysisResult` + `RuleCheckDetail` — valor de retorno del Prompt Maestro |
| `ml_model_entity.py` | `MLModel` entity (types: xgboost/lightgbm/sklearn/nn) |
| `model_run_entity.py` | `ModelRun` entity (statuses: running/success/failed) |
| `ml_model_repository.py` | ABC interface `MLModelRepository` |
| `model_run_repository.py` | ABC interface `ModelRunRepository` |
| `market_recommendation_entity.py` | `MarketRecommendation` + `RecommendationItem` (dataclass con `to_dict` / `from_dict`) |
| `market_recommendation_repository.py` | ABC interface `MarketRecommendationRepository` (`create`, `get_latest`) |

### Repositorios
| Domain (interfaz) | Infrastructure (impl) |
|-------------------|-----------------------|
| `domain/ml_model_repository.py` | `infrastructure/ml_model_repository_impl.py` |
| `domain/model_run_repository.py` | `infrastructure/model_run_repository_impl.py` |
| `domain/market_recommendation_repository.py` | `infrastructure/market_recommendation_repository_impl.py` |

### LLM Clients (`app/modules/agent/llm/`)
| Archivo | Clase | Cubre |
|---------|-------|-------|
| `llm_client.py` | `LLMClient` (ABC), `LLMCompletion`, `elapsed_ms` | Interfaz: `complete(system, user) -> LLMCompletion` (`text`, `provider`, `model`, `latency_ms`, `failed_providers`); cada cliente mide su llamada con `time.perf_counter()` |
| `llm_services.py` | `LLMServiceSpec`, `LLM_SERVICE_CATALOG` | Catálogo: nombre, base_url y qué settings dan API key y modelo |
| `groq_client.py` | `GroqLLMClient` | Groq con SDK `groq`: `chat.completions.create`, `max_completion_tokens`, `max_retries=0` |
| `gemini_client.py` | `GeminiLLMClient` | Gemini con SDK `google-genai`: `models.generate_content`, prompt en `system_instruction`, `max_output_tokens`, timeout en ms, `HttpRetryOptions(attempts=1)` |
| `ollama_client.py` | `OllamaLLMClient` | Ollama Cloud con SDK `ollama`: host `https://ollama.com` + `Authorization: Bearer`, `options={temperature, num_predict}`; devuelve `message.content` (el razonamiento va aparte en `message.thinking`) |
| `rotating_client.py` | `RotatingLLMClient` | Pool: round-robin (turno por proceso) + failover; devuelve el `LLMCompletion` del que respondió con `latency_ms` de la consulta completa y `failed_providers`; si fallan todos, `LLMCallError(provider="pool")` |
| `llm_factory.py` | `LLMClientFactory` | `create()` arma el pool según `LLM_SERVICES`; `describe()` lista los servicios activos (log de arranque en `app_factory._lifespan`) |
| `json_response.py` | `parse_json_object` | Parser genérico de la respuesta: quita el bloque ```` ``` ````, rechaza `NaN`/`Infinity`, exige un objeto (`LLMParseError` si no). Lo usan las recomendaciones; `AnalyzeService` tiene el suyo |

**Catálogo de servicios:**
- groq → `GroqLLMClient` · `GROQ_API_KEY` · `GROQ_MODEL` (default `moonshotai/kimi-k2-instruct-0905`)
- gemini → `GeminiLLMClient` · `GEMINI_API_KEY` · `GEMINI_MODEL` (default `gemini-3.5-flash-lite`)
- ollama → `OllamaLLMClient` (host `https://ollama.com`) · `OLLAMA_API_KEY` · `OLLAMA_MODEL` (default `nemotron-3-ultra`)

### Servicios (`app/modules/agent/services/`)
| Subdir | Servicios |
|--------|-----------|
| `agent/` | `analyze_service.py` — Prompt Maestro (4 fases) |
| `models/` | `list_models_service.py`, `get_model_service.py`, `create_model_service.py`, `update_model_service.py` |
| `model_runs/` | `list_model_runs_service.py`, `create_model_run_service.py`, `finish_model_run_service.py` |
| `recommendations/` | `generate_market_recommendations_service.py` (candidatos → estrategias → LLM → filtro determinista → guardar), `get_latest_market_recommendation_service.py` |

### Recomendaciones de mercados (`GenerateMarketRecommendationsService.generate(user_id, asset_class)`)
1. `ListTrendExplorerService.list(asset_class)` de [M2](M02-MARKET-DATA.md) (con tickers de 24 h). Candidatos: filas con métricas y `direction` en `up` / `sideways`, o `down` si `is_perpetual` (2026-12-09), máx. 30 (`RECOMMENDATION_NO_CANDIDATES` 422 si no hay).
2. Estrategias de [M5](M05-STRATEGIES.md): la versión más alta de cada nombre (`_version_key`), `is_valid_type()`, `is_coherent()` e `is_valid_direction()` (incluye las de corto) (`RECOMMENDATION_NO_STRATEGIES` 422 si no queda ninguna).
3. Prompt de sistema en inglés (`_SYSTEM_PROMPT`, pide 3–5 recomendaciones y los textos en español; desde 2026-12-09 dice que los cortos solo van en perpetuos y que el spot solo compra); mensaje con secciones `=== … ===` (candidatos con métricas y 24 h; estrategias con id, tipo, régimen, **dirección** y timeframe). El mismo dict va a `market_snapshot`.
4. `LLMCallError` → `RECOMMENDATION_LLM_CALL_FAILED` (502); `LLMParseError` → `RECOMMENDATION_LLM_PARSE_ERROR` (502, `meta.raw`).
5. Filtro determinista (`_validate_items`): símbolo candidato, estrategia elegible, régimen que encaja (`_fits(strategy, direction, is_perpetual)`: un corto solo en perpetuos; régimen `null` no sirve para comprar en `down`), sin repetir símbolo, `reasoning` no vacío; textos recortados a 600 caracteres (`summary` a 1000), máx. 5. Ninguna válida → `RECOMMENDATION_EMPTY` (502).
6. `repo.create(...)` + `repo.commit()` (rollback si falla).

### Prompt Maestro — 4 fases (`AnalyzeService.analyze`, desde 2026-12-09)
0. **Carga y validaciones** (errores HTTP): estrategia, cuenta (propia), símbolo, timeframe; `direction = strategy.direction` y, si es `short` y el símbolo no es perpetuo → `AGENT_SHORT_NEEDS_PERPETUAL` (422). Últimas **20 velas** (`_RECENT_CANDLES`, `to_ts = as_of`; precio actual = cierre de la más nueva); features de la vela; el conjunto debe cubrir `missing_for_rules` + `level_feature_keys` (`AGENT_FEATURE_SET_INCOMPATIBLE`, `meta.missing`); capital (del fondo o saldo libre).
1. **Fase 1 — Régimen:** `strategy.parameters.regime_required` vs `features.regime`. Si no coincide → `REGIME_MISMATCH`. `None` = acepta cualquier régimen.
2. **Fase 2 — Reglas:** evalúa cada `{indicator, operator, value}` contra features. Si ALGUNA falla → `RULES_NOT_MET`.
3. **Fase 3 — Niveles, tamaño y R/R (Python, `Decimal`):** `compute_levels(direction, último cierre, features, strategy.parameters)`; `None` → `LEVELS_UNAVAILABLE`. `size = capital × risk_pct / |entry − SL|`, recortado a `capital / entry` (1x), `risk_pct` acotado al 1 %. `rr_ratio < AGENT_MIN_RR_RATIO` (2.0) → `RR_RATIO_TOO_LOW` **sin llamar al LLM** (con niveles, tamaño y R/R en el resultado).
4. **Fase 4 — Veto del LLM:** `_build_user_message` arma "TRADE TO REVIEW" (símbolo, timeframe, dirección `LONG (buy)` / `SHORT (sell, perpetual 1x)`, entrada, SL y TP con su distancia en ATRs, R/R, tamaño, capital y riesgo), estrategia, régimen, reglas, indicadores del conjunto (incluidos `dist_ema20_atr` y `atr_pct`) y las 20 velas de la más vieja a la más nueva (OHLC, rango en ATRs, sube/baja) con la distancia al máximo y al mínimo de 20 velas en ATRs. `decision != "APPROVED"` → `LLM_REJECTED`; si no, `APPROVED`. Entry/SL/TP del resultado son siempre los de Python.

Antes (hasta 2026-12-08): fase 3 = el LLM proponía entry/SL/TP con validaciones `AGENT_LLM_MISSING_PRICES`, `INCONSISTENT_LEVELS`, `ENTRY_TOO_FAR`; fase 4 = R/R después del LLM.

Firma: `analyze(symbol_id, timeframe_id, strategy_id, account_id, feature_set_id, owner_id=None, risk_pct=None, as_of=None)`. `owner_id` lo pasa la ruta (`write_scope`; la ruta exige super admin); `risk_pct` y `as_of` los pasa [M7](M07-BOTS-SIGNALS.md).

Los resultados de la fase 4 (`LLM_REJECTED`, `APPROVED`) llevan `llm_provider`, `llm_model`, `llm_latency_ms` y `llm_failed_providers`; `to_dict()` los expone en `"llm"` (`null` si no se llamó al LLM: régimen, reglas, `LEVELS_UNAVAILABLE` y `RR_RATIO_TOO_LOW`). El error `AGENT_LLM_PARSE_ERROR` los incluye en `meta`. `AnalysisResult.direction` (`long` | `short`, `None` en resultados viejos) va en `to_dict()`; `meta` suma `direction` y `features_snapshot` incluye `dist_ema20_atr`, `atr_pct`, `bb_mid` y `bb_bandwidth`.

### Provider (`app/modules/agent/providers/agent_provider.py`)
- `AgentServiceFactory` — instancia repos propios + borrowed de strategies, accounts, features, market
- `LLMClientFactory.create(settings)` se llama por request (respeta cambios de config en runtime)
- `generate_market_recommendations()` arma un `ListTrendExplorerService` con los repos de market prestados y `CcxtTickerGateway()`; `get_latest_market_recommendation()` solo usa el repo propio

### Endpoints REST
| Método | Ruta | Auth | Nota |
|--------|------|------|------|
| POST | `/api/agent/analyze` | token (la cuenta debe ser del usuario; admin: cualquiera) | Prompt Maestro — retorna 200 siempre (APPROVED o REJECTED); rate limit `AGENT_ANALYSES_PER_MINUTE` por usuario (429) |
| GET | `/api/models` | token | Lista modelos ML; filtro: `?status=active` |
| POST | `/api/models` | admin | Crea modelo ML |
| GET | `/api/models/{id}` | token | Detalle de modelo |
| PUT | `/api/models/{id}` | admin | Actualiza modelo (status/artifact_uri/meta) |
| GET | `/api/model-runs` | token | Lista runs; requiere `?model_id=X` |
| POST | `/api/model-runs` | admin | Crea run (status=running) |
| POST | `/api/model-runs/{id}/finish` | admin | Finaliza run (success/failed + metrics) |
| GET | `/api/recommendations/markets/latest` | token | Última recomendación: `{recommendation: {...} \| null}` |
| POST | `/api/recommendations/markets` | super admin | Body `{asset_class?}`. Llama al LLM y guarda (201); rate limit `MARKET_RECOMMENDATIONS_PER_MINUTE` por usuario (429). Mensajes en `rest/recommendations/error_messages.py` |

Routers registrados en `app/app_factory.py` (dentro de `api_routers`, con `prefix=settings.API_PREFIX`; los routers declaran `/agent`, `/models`, `/model-runs`, `/recommendations`):
```python
from app.modules.agent.rest import agent_router, models_router, model_runs_router, recommendations_router
```

### Frontend
- Se eliminó `frontend/src/modules/agent` (página `analyze.tsx`, `analysis-result-panel.tsx`, api y labels). `routes/_app/agent.tsx` solo redirige a `/dashboard`.
- El análisis se usa desde `bots/components/analyze-now-button.tsx` ([M7](M07-BOTS-SIGNALS.md)); el resultado se ve en `signal-detail-sheet.tsx`.
- `POST /api/agent/analyze` sigue disponible en la API (sin UI).
- `models` / `model_runs` siguen sin UI.
- Recomendaciones: `market/components/ai-recommendations-panel.tsx` en `market/pages/explorer.tsx`, con `market/api/recommendations.api.ts` y sus hooks (detalle en [M2](M02-MARKET-DATA.md)). "Crear agente" pasa `symbol_id` y `strategy_id`; `routes/_app/agents/new.tsx` acepta `strategy_id` y `bots/pages/agent-new.tsx` lo usa por defecto y, al pasar del paso 1 al 2, completa el conjunto de indicadores recomendado y el nombre sugerido.

### Settings LLM/Agent (en `app/common/config/settings.py`)
```python
LLM_SERVICES        # orden de rotación, CSV (default: "groq,gemini,ollama")
GROQ_API_KEY        # sin key → groq se omite del pool
GROQ_MODEL          # default: moonshotai/kimi-k2-instruct-0905
GEMINI_API_KEY      # Google AI Studio; sin key → gemini se omite del pool
GEMINI_MODEL        # default: gemini-3.5-flash-lite
OLLAMA_API_KEY      # Ollama Cloud; sin key → ollama se omite del pool
OLLAMA_MODEL        # default: nemotron-3-ultra
LLM_TIMEOUT_SECONDS # timeout por llamada antes del failover (default: 60)
LLM_TEMPERATURE     # compartido por todos los servicios (default: 0.1)
LLM_MAX_TOKENS      # compartido por todos los servicios (default: 4096)
AGENT_MIN_RR_RATIO  # ratio R/R mínimo (default: 2.0)
AGENT_MASTER_PROMPT # prompt del sistema configurable (env var); vacío = _DEFAULT_SYSTEM_PROMPT (veto con 5 señales de alarma)
AGENT_ANALYSES_PER_MINUTE    # análisis por usuario y minuto en /agent/analyze y /signals/generate (default: 6)
MARKET_RECOMMENDATIONS_PER_MINUTE # pedidos de recomendaciones por usuario y minuto (default: 2, mínimo 1)
```

## Gotchas críticos

- **Pool vacío:** si ningún servicio de `LLM_SERVICES` tiene API key, la app arranca igual (warning `[llm] ningún servicio LLM configurado`) y cada análisis devuelve `AGENT_LLM_CALL_FAILED` (502). Ya no existen `LLM_PROVIDER` / `LLM_MODEL` / `LLM_API_KEY` / `LLM_BASE_URL` ni los clientes de Anthropic/Ollama.
- **Turno por proceso:** con varios workers de uvicorn cada uno lleva su propio turno; la rotación es aproximada, no estricta entre workers.
- **Failover suma latencia:** si el servicio del turno se cuelga, el análisis espera hasta `LLM_TIMEOUT_SECONDS` (60 s) antes de probar el siguiente.
- **El failover solo cubre errores de llamada** (red, 429, 5xx, timeout). Un JSON inválido sigue siendo `AGENT_LLM_PARSE_ERROR` y no pasa al siguiente servicio.
- **Gemini y `LLM_MAX_TOKENS`:** Gemini 3.x razona antes de responder y esos tokens cuentan contra `max_tokens`. Síntoma: `AGENT_LLM_PARSE_ERROR` con respuesta vacía o JSON cortado solo cuando responde gemini → causa: `LLM_MAX_TOKENS` bajo (p. ej. 1024 de un `.env` antiguo) → solución: 4096 o más.
- **Modelo de Gemini retirado o renombrado:** el síntoma es un 404 de gemini en el log y el failover pasando a groq → ajustar `GEMINI_MODEL`.
- **Capa gratuita de Gemini:** 500 peticiones/día y 15 RPM con `gemini-3.5-flash-lite`; al agotarse responde 429 y el failover pasa a Groq. Además, Google puede usar el contenido enviado para mejorar sus productos (el capital y el contexto de mercado salen del sistema); en la capa de pago no.
- **Ollama Cloud free:** una sola petición a la vez y una cuota mensual medida por tiempo de GPU; `nemotron-3-ultra` es de los modelos que más la gastan. Si dos análisis coinciden o se agota la cuota, Ollama responde con error y el failover pasa a Groq. Si la cuota se acaba muy rápido, cambiar a `OLLAMA_MODEL=nemotron-3-super`.
- **Nombre del modelo en Ollama Cloud:** por API directa se usa el nombre de `https://ollama.com/api/tags` (`nemotron-3-ultra`), **sin** el sufijo `:cloud` de la app/CLI local; con `:cloud` da 404.
- `POST /api/agent/analyze` responde 200 también cuando la operación es **RECHAZADA**: mirar el veredicto en `data`, no el código HTTP.
- **Solo los indicadores del conjunto:** el prompt y `features_snapshot` incluyen solo las claves presentes en las features (las del conjunto del bot, ver [M3](M03-FEATURE-ENGINEERING.md)). Si a una regla de la estrategia le falta su indicador, el análisis falla con `AGENT_FEATURE_SET_INCOMPATIBLE` (422) en vez de rechazar la regla en silencio.
- ~~**Hueco de seguridad:** `POST /api/agent/analyze` no comprobaba la propiedad de `account_id`~~ — resuelto el 2026-10-19 (`owner_id` → `AGENT_ACCOUNT_NOT_FOUND`).
- **El prompt dice el riesgo real:** la línea `Risk/Trade` del mensaje al LLM usa el `risk_pct` efectivo (acotado), no el de la estrategia.
- ~~**`ENTRY_TOO_FAR` en mercados muy tranquilos**~~ — ya no aplica (2026-12-09): la entrada es el último cierre y `AGENT_MAX_ENTRY_ATR_DISTANCE` se quitó de `settings.py` y `.env.example` (si sigue en un `.env`, se ignora).
- **`AGENT_MASTER_PROMPT` en el `.env` pisa el prompt nuevo (2026-12-09):** síntoma: la IA rechaza por "indicadores mixtos" o cautela genérica → causa: un prompt propio en el `.env` (p. ej. el viejo que pedía precios). Sigue funcionando, porque solo se exige `decision` y los precios se ignoran, pero pierde los criterios de veto → solución: dejar `AGENT_MASTER_PROMPT=` vacío o copiar los criterios de `_DEFAULT_SYSTEM_PROMPT`.
- **Corto en spot:** una estrategia en corto (incluidas las viejas `trend_down` sin `direction`, [M5](M05-STRATEGIES.md)) sobre un símbolo spot falla con `AGENT_SHORT_NEEDS_PERPETUAL` (422), no con un rechazo. Usar el perpetuo (`BTC/USDT:USDT`).
- **Conjunto sin ATR:** desde el 2026-12-09 el conjunto debe calcular `atr_14` (y `bb_mid` si el TP es la banda media) aunque ninguna regla lo use; si no, `AGENT_FEATURE_SET_INCOMPATIBLE` con `meta.missing`. Los tres conjuntos sembrados lo calculan (Tendencia no calcula `bb_mid`).
- **Señales viejas:** las anteriores al 2026-12-09 pueden tener `INCONSISTENT_LEVELS` o `ENTRY_TOO_FAR`; el front conserva sus etiquetas. Sus niveles los puso el LLM.
- **Diagnóstico del 2026-12-09 (por qué no había operaciones):** 87 señales, 0 aprobadas (64 `REGIME_MISMATCH`, 23 `RULES_NOT_MET`); ninguna llegó al LLM y no hubo órdenes ni posiciones. El mercado cayó fuerte (BTC 74.395 → 49.624, −33 %; UNI −42 %; oro −13,5 %) y no hubo ni una vela con EMA20 > EMA50 > EMA200 en BTC 1h (345) ni en oro 4h (321): las estrategias de tendencia, que solo compraban, no podían disparar. El detector de régimen viejo además decía `trend_up` con las EMAs bajistas (ruido, [M3](M03-FEATURE-ENGINEERING.md)) y faltaba ≈ 18 % de las velas 1h ([M2](M02-MARKET-DATA.md)). El sistema hizo bien en no comprar; para operar en caídas hacían falta los cortos.
- **Llamada desde M7:** `GenerateSignalService` llama a `analyze` con `risk_pct` y `as_of`; los mocks deben esperarlos (ver `tests/bots/test_generate_signal_service.py`).
- `regime_required = None` acepta cualquier régimen (fase 1 no filtra).
- **Mocks de `LLMClient`:** `complete()` devuelve un `LLMCompletion`, no un `str`. Un mock con `return_value = '{...}'` rompe con `AttributeError: 'str' object has no attribute 'text'` (ver `make_service` en `tests/agent/test_analyze_service.py`).
- El `AnalyzeService` lo reutiliza [M7](M07-BOTS-SIGNALS.md) a través de `BotServiceFactory._build_analyze_service()`; un cambio de firma aquí rompe la generación de señales.
- **Recomendaciones: escalas distintas.** La tendencia del explorador es diaria y las estrategias operan en 1h/4h: una recomendación es contexto para elegir mercado, no una señal. Cada operación del agente pasa igual por régimen, reglas, 1 % y 2:1 (el panel lo dice).
- **Recomendaciones: tarda.** El POST espera al LLM (hasta `LLM_TIMEOUT_SECONDS` por servicio, más el failover); la ruta es síncrona (threadpool) y el front muestra "Analizando…".
- **Recomendaciones: `RECOMMENDATION_EMPTY`** no es un fallo de red: la IA respondió, pero nada pasó el filtro (p. ej. inventó ids o eligió estrategias de otro régimen). El texto crudo queda en el log (`[recommendations] ninguna recomendación válida`).
- **Recomendaciones y versiones viejas:** solo se ofrece la versión más alta de cada nombre de estrategia (no hay `is_active` en `strategies`); comparar versiones por número (`1.10.0` > `1.9.0`).

## Tests

- `tests/agent/test_analyze_service.py` — 24 tests unitarios, LLM 100% mockeado
  - `TestAnalyzeDataLoading` (6), `TestRegimeFilter` (3), `TestRulesValidation` (3)
  - `TestLLMIntegration` (4), `TestPositionSizing` (1), `TestFullApprovedPath` (1)
  - `TestRRFilter` (6, desde 2026-12-09): R/R bajo → rechazo **sin llamar al LLM**, R/R suficiente → aprobada, precios del LLM ignorados, corto en spot → `AGENT_SHORT_NEEDS_PERPETUAL`, corto en perpetuo con niveles en espejo, el LLM recibe la operación calculada
- **Huecos:** `LLMClientFactory`, `RotatingLLMClient`, `GroqLLMClient`, `GeminiLLMClient`, `OllamaLLMClient`, servicios de `models` / `model_runs`, `GenerateMarketRecommendationsService` / `parse_json_object` y rutas REST.

## Riesgos

- **Coste y latencia:** cada análisis es una llamada a un LLM externo; los *rate limits* de las capas gratuitas de Groq, Gemini y Ollama Cloud son el motivo del pool.
- **Salida no determinista:** desde el 2026-12-09 el LLM ya no pone niveles; solo decide aprobar o vetar. Su veto sigue siendo no determinista: la misma operación puede pasar con un servicio del pool y no con otro.
- **Veto demasiado blando o demasiado duro:** el prompt aprueba por defecto. Si las 5 señales de alarma no filtran las malas entradas, la IA aporta poco; si un servicio las interpreta con exceso de celo, el agente vuelve a no operar. Medirlo (ver Posibles mejoras).
- **Privacidad:** el contexto de mercado y el capital se envían a los servicios externos del pool (las recomendaciones solo envían datos públicos de mercado y la lista de estrategias, sin capital).
- **Sesgo de seguir la recomendación:** la IA puede sugerir con confianza un mercado que luego no funciona; las recomendaciones no se evalúan después (ver Posibles mejoras).

## Historial

- **2026-03** — Módulo completado por un compañero: multi-provider, Prompt Maestro 4 fases, CRUD `models` / `model_runs`, UI `/agent`, 20 tests.
- **Posterior** — Panel de error y mejor manejo de errores en la página de análisis (commit `d8b2e43`).
- **2026-10-08** — API headless (/api), páginas migradas a React (frontend/).
- **2026-10-08** — El prompt usa solo los indicadores del conjunto; nuevo error `AGENT_FEATURE_SET_INCOMPATIBLE`. Se retira la página `/#/agent`: el análisis vive en cada agente ("Analizar ahora").
- **2026-10-19** — Pool de servicios LLM con rotación round-robin y failover (Groq + Gemini + Ollama Cloud) reemplaza el multi-provider de `LLM_PROVIDER`; se retira `AnthropicLLMClient`; un cliente por proveedor con su SDK oficial (`groq`, `google-genai`, `ollama`; se retira `openai`), `LLM_TIMEOUT_SECONDS` (60 s), sin reintentos del SDK y `LLM_MAX_TOKENS` 4096. Cerebras (sin capa gratuita) y OpenRouter (capa gratuita muy limitada) se probaron y se quitaron el mismo día.
- **2026-10-19** — `complete()` devuelve `LLMCompletion` (servicio, modelo, latencia, servicios fallidos); el `AnalysisResult` y la señal de [M7](M07-BOTS-SIGNALS.md) los guardan.
- **2026-11-26** — **Recomendaciones de mercados de la IA** en Explorar mercados: tabla `market_recommendations` (migración `20c09f2944b4`), `GenerateMarketRecommendationsService` (candidatos del explorador + estrategias → LLM → filtro determinista → historial), `GET /api/recommendations/markets/latest`, `POST /api/recommendations/markets` (super admin, `MARKET_RECOMMENDATIONS_PER_MINUTE`), parser `llm/json_response.py`, panel en el front y `?strategy_id=` en el asistente de agentes.
- **2026-10-19** — Auditoría de seguridad: propiedad de la cuenta en `/agent/analyze` (antes exponía saldos ajenos), rate limit por usuario (`AGENT_ANALYSES_PER_MINUTE`) en `/agent/analyze` y `/signals/generate`, `risk_pct` acotado al 1 %, rechazos `INCONSISTENT_LEVELS` y `ENTRY_TOO_FAR` (`AGENT_MAX_ENTRY_ATR_DISTANCE`), JSON estricto, `confidence` en [0, 1], posición y R/R en `Decimal`, parámetro `as_of` para las señales automáticas.
- **2026-12-09** — **Niveles en Python y la IA solo veta (y cortos):** diagnóstico sobre la BD — 87 señales, 0 aprobadas (64 `REGIME_MISMATCH`, 23 `RULES_NOT_MET`), ninguna llegó al LLM, 0 órdenes; mercado en caída (BTC −33 %, UNI −42 %, oro −13,5 %) con estrategias que solo compraban. Cambios: fase 3 calcula entrada (último cierre), SL/TP (`compute_levels` de [M5](M05-STRATEGIES.md), largo y corto), tamaño (tope 1x) y R/R en Python, con `RR_RATIO_TOO_LOW` antes del LLM y `LEVELS_UNAVAILABLE`; fase 4 = veto del LLM con prompt de "gestor de riesgo" (5 señales de alarma, aprobar por defecto) y las últimas 20 velas. Fuera `ENTRY_TOO_FAR`, `INCONSISTENT_LEVELS`, `AGENT_LLM_MISSING_PRICES`, `AGENT_INVALID_PRICE_RISK` y `AGENT_MAX_ENTRY_ATR_DISTANCE`. Nuevos `AGENT_SHORT_NEEDS_PERPETUAL`, `AnalysisResult.direction`, compatibilidad con `level_feature_keys`. Recomendaciones: perpetuos bajistas y estrategias en corto. 24 tests.
