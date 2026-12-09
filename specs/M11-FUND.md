# Módulo 11 — Fondo común (Fund) ✅ COMPLETO

← [Índice de módulos](_ROOT.md)

## Ficha

| Campo | Valor |
|---|---|
| Estado | ✅ Completo (6 de 6 fases del plan del fondo común) |
| Avance | F1 roles ✅ · F2 billetera ✅ · F3 libro y depósitos ✅ · F4 agentes y liquidación ✅ · F5 salidas, comisión y retiros ✅ · F6 resumen, conciliación, avisos, comprobantes y retiro de M10 ✅ · **Retiros entre billeteras (2026-10-26) ✅** |
| Madurez (estimada) | 75 % — ver [Avance](#avance) |
| Tablas | `fund_settings`, `ledger_entries`, `deposit_requests`, `agent_pools`, `agent_settlements`, `unit_lots`, `allocation_orders`, `fee_schedules`, `commission_share_versions`, `redemption_requests`, `settlement_redemptions`, `commission_credits`, `payout_methods`, `withdrawal_requests`, `withdrawal_receipts` (R/W); `alert_events` (W, avisos de [M9](M09-ALERTS.md)); `platform_wallet`, `accounts` (R, [M4](M04-ACCOUNTS-PORTFOLIO.md)); `bots` ([M7](M07-BOTS-SIGNALS.md)), `fills`, `orders`, `positions` ([M8](M08-ORDERS-EXECUTION.md)), `symbols`, `users` (R) |
| Depende de | [M1](M01-AUTH.md) (roles super admin / socio / inversor), [M4](M04-ACCOUNTS-PORTFOLIO.md) (billetera de la plataforma y `WalletGateway`) |
| Lo usan | [M7](M07-BOTS-SIGNALS.md) (regla del 1 % sobre el capital del agente) y [M8](M08-ORDERS-EXECUTION.md) (drawdown del RiskGate) vía `FundCapitalPort`. Reemplazó a [M10](M10-BILLING.md) (retirado en la F6) |
| Prefijo API | `/api/fund/settings`, `/api/fund/deposits`, `/api/fund/me`, `/api/fund/participants`, `/api/fund/agents`, `/api/fund/allocations`, `/api/fund/redemptions`, `/api/fund/fees`, `/api/fund/commission-shares`, `/api/fund/commissions`, `/api/fund/withdrawals`, `/api/fund/overview` |
| Frontend | `frontend/src/modules/fund` |
| Última revisión | 2026-12-09 (capital del agente con cortos de perpetuos: lo abierto con signo; no se liquida con un corto abierto) |

## Descripción

**En palabras simples:** toda la plataforma usa una sola billetera de Binance para el dinero de todos (propietarios, socios e inversores). Este módulo lleva la cuenta de cuánto le corresponde a cada persona: un **libro mayor** donde cada movimiento queda escrito y nunca se edita. El dinero **solo se mueve entre billeteras** (decisión legal, 2026-10-26): entra por **depósitos en USDT** desde la billetera de la persona, que se verifican solos contra el exchange, y sale por **retiros a su dirección cripto**, que se comprueban contra el historial de Binance. No hay transferencias bancarias.

**Qué hace (F3):**
- Cada persona tiene dos saldos: **pendiente de asignar** (depósito confirmado que aún no pasó por un agente; no se retira) y **disponible** (viene de un agente o de comisiones; se retira — se llena desde la F4).
- **Depósitos verificados:** la persona ve la red y la dirección de la billetera, envía USDT y registra txid + monto. El scheduler busca el txid en los depósitos del exchange: si coincide y no supera el tope, se confirma solo; si no, queda **en revisión** para un super admin. Se acredita lo que reporta el exchange.
- **Depósitos sin reclamar:** los que entraron a la billetera sin solicitud; un super admin los asigna a su dueño con una nota.
- **Devolución excepcional** de saldo pendiente (super admin, con motivo).
- **Ajustes del fondo:** redes de depósito (dirección leída del exchange), tope de confirmación automática, vencimiento de solicitudes y permanencia mínima.

**Qué hace (F4):**
- **Agentes del fondo:** un super admin abre al fondo un agente que opera sobre la billetera con un par en USDT. Cada uno tiene un **pool**: equity exacta de su última liquidación y **unidades** en circulación; **NAV = equity ÷ unidades** (1 en la primera liquidación).
- **Asignar dinero:** un super admin pone en cola dinero de una persona (de su saldo pendiente o disponible) para un agente.
- **Liquidación:** con el agente pausado o detenido y sin posiciones ni órdenes abiertas, se calcula la equity exacta (ventas − compras − comisiones en USDT desde la anterior), el NAV, y se aplica la cola: cada asignación sale del saldo de la persona y se convierte en un **lote** de unidades al NAV. Vista previa antes de confirmar.
- **La regla del 1 % y el drawdown** de un agente del fondo usan **su** capital (equity liquidada + resultado desde entonces, con lo abierto a costo), no el saldo de la billetera. Un agente sobre la billetera sin pool no opera (capital 0).

**Qué hace (F5):**
- **Sacar dinero de un agente:** cada persona pide una salida (un monto o "todo"). Queda en cola y se aplica en la **próxima liquidación**, al NAV de ese momento. Salen primero los lotes más antiguos (FIFO) y solo los que cumplen la **permanencia mínima**; si no alcanza, sale lo que cumple y el resto sigue en el agente (queda informado como pendiente).
- **Comisión escalonada** (versionada, pública para todos): cada tramo de retorno paga su % solo sobre la parte de la ganancia que cae en él, como los impuestos. Se cobra sobre la ganancia de los lotes que salen (valor − costo); con pérdida, 0. El capital propio de los propietarios paga igual.
- **Reparto de la comisión** entre super admin y socios según % versionados que suman 100 %; el residuo del redondeo va al de menor id. Cada parte entra al **disponible** de quien la recibe.
- **Retiros:** del disponible libre (disponible − retiros por enviar − asignaciones en cola desde el disponible), a una **dirección cripto** propia (red de las que acepta el fondo + dirección + memo, cifrada) que se puede usar **48 h** después de registrarla. Desde el 2026-10-26 un super admin envía desde Binance y registra el **txid**; la app lo busca en el historial de retiros de Binance (solo lectura). El asiento `withdrawal` descuenta el monto pedido; la **comisión de red la paga la persona** (recibe monto − comisión). También puede rechazar con motivo; la persona anula mientras está por enviar. (Hasta el 2026-10-26: banco/Nequi pagado en COP con tasa y referencia.)

**Qué hace (F6):**
- **Resumen del fondo** para propietarios y socios: billetera (total, libre, en órdenes), capital por agente, saldos de las personas, retiros por pagar, depósitos por resolver, lo que ganó cada propietario o socio y la **conciliación**: billetera − capital de los agentes − pendiente − disponible = diferencia, con la causa probable cuando no es ≈ 0.
- **Mis ganancias** en Mi saldo (realizada neta de comisión, no realizada en los agentes, comisiones recibidas) y **extracto CSV** del libro.
- **Comprobante del pago** de un retiro (PDF / PNG / JPG, máx. 5 MB) guardado en la BD; lo sube un super admin al pagar o después y lo descargan la persona y el staff. Desde el 2026-10-26 es opcional: el txid ya es la prueba del envío.
- **Avisos** en la campana y, si están configurados, por correo y Telegram al chat de la persona: depósito confirmado / rechazado, entrada y salida aplicadas al liquidar, retiro enviado (recibido, comisión de red, red, dirección abreviada, txid y enlace al explorador) / rechazado; a los super admin, depósito en revisión y retiro nuevo.
- **M10 retirado** (inversores, cuentas administradas, períodos, comisiones con HWM y aportes): el fondo común lo reemplaza.

## Páginas

Hash routing: la URL real es `/#/<ruta>`.

**Todos los roles (super admin, socio, inversor):**
- `/#/my-fund` — **Mi saldo** (menú Mi inversión): tarjetas Pendiente de asignar / Disponible / Total, instrucciones para depositar (red, dirección con botón de copiar, memo si aplica, aviso de usar la misma red), "Registrar depósito" (red, monto, txid), pestañas **Mis agentes** (F4: agente, estado, aportaste, vale hoy, resultado y fecha de la liquidación; F5: **Sacar dinero**, salidas en cola con Anular y "Lo que salió de tus agentes" con la comisión tramo por tramo), **Retiros** (F5: mis retiros con Anular y mis direcciones de retiro con Agregar / Quitar; desde el 2026-10-26 con la comisión de red y lo que llega al pedir, y en cada envío lo recibido, la comisión y el txid con enlace al explorador), **Comisión** (F5: tabla vigente y, si la persona recibe comisión, el total recibido), **Mis depósitos** (estado, motivo de revisión o de rechazo, Anular si está pendiente) y **Movimientos** (libro). Desde la F4 también la tarjeta **En agentes** y el total con lo invertido. F6: tarjeta **Lo que has ganado** y **Descargar extracto (CSV)** en Movimientos; en Retiros, **Comprobante** para descargar. F5: botón **Retirar** (habilitado si hay saldo retirable) y la tarjeta Disponible muestra lo reservado en retiros por pagar.

**Staff (super admin y socio; el socio sin acciones):**
- `/#/admin/fund` — **Resumen del fondo** (F6, primera de Administración → Fondo): tarjetas Billetera / En agentes / Retiros por pagar / Depósitos por resolver, **Conciliación** (con "Todo cuadra" o la causa probable), saldos de las personas, capital por agente y ganancias de propietarios y socios. El inversor no la ve.
- ~~`/#/admin/fund-agents`~~ — **Agentes del fondo** se retiró del menú el 2026-12-01: la lista de agentes con su capital está en **Resumen del fondo** (`/#/admin/fund`, cada agente enlaza a su pestaña Fondo) y abrir un agente al fondo se hace desde su detalle. `/#/admin/fund-agents` y `/#/admin/fund-agents/:poolId` redirigen a `/#/admin/fund`.
- `/#/live-agents/:id` → pestaña **Fondo** (desde 2026-12-01; agentes reales, staff; `?tab=fund` la abre directo): todo el fondo del agente (`PoolPanel`); sin pool, **Abrir al fondo** o el motivo. Aviso **Sin dinero asignado** en la cabecera del agente — [M7](M07-BOTS-SIGNALS.md). Contenido: tarjetas (capital hoy, saldo liquidado, valor de unidad, participantes), pestañas Participantes (unidades, participación, aportó, vale), En cola (Cancelar), **Salidas en cola** (F5, Anular) y Liquidaciones (F5: salió y comisión); **Asignar dinero** y **Liquidar** (vista previa: saldo anterior, resultado, NAV, quién sale con valor, comisión, neto y desglose, salidas que esperan la permanencia, quién entra, comisiones en otra moneda y lo que impide liquidar).
- `/#/admin/withdrawals` — **Retiros** (F5, Administración → Fondo): filtros por estado (por defecto "Por enviar") y persona; **Registrar envío** (red, dirección, memo y monto con copiar; txid con **Buscar en Binance**, que muestra estado, enviado, comisión y si fue a la dirección; recibido y comisión a mano si Binance no lo muestra; nota y comprobante opcional) y **Rechazar** (motivo); en los enviados, **Adjuntar / Cambiar comprobante** y descargarlo.
- `/#/admin/commissions` — **Comisiones** (F5): tabla de comisión (Publicar / Cambiar, hasta 10 tramos), reparto entre super admin y socios (Definir / Cambiar, suma 100 %) y comisiones recibidas por persona.
- `/#/admin/deposits` — **Depósitos** (Administración → Fondo): pestaña Solicitudes con filtros por estado (por defecto "Todos los estados") y persona, Confirmar (monto + nota) y Rechazar (motivo); pestaña **Sin reclamar** con Asignar; "Verificar ahora".
- `/#/admin/participants` — **Participantes**: cada persona con cuenta y sus saldos, totales del fondo, panel lateral de movimientos y "Devolver" (solo si tiene saldo pendiente).
- `/#/admin/fund-settings` — **Ajustes del fondo**: redes de depósito ("Cambiar redes": en live casillas con las redes del exchange; en práctica, red y dirección a mano) y reglas (permanencia mínima, tope de confirmación automática, vencimiento).

## Entregables

- ✅ (F3, 2026-10-23) Tablas `fund_settings`, `ledger_entries`, `deposit_requests` (migración `00abfeaac3b4`)
- ✅ Dominio: `FundSettings`, `DepositNetworkConfig`, `LedgerEntry`, `FundBalances`, `DepositRequest` (+ `normalize_txid`, `amounts_match`)
- ✅ Verificación automática por txid en el scheduler (`verify_fund_deposits`, después de sincronizar la billetera)
- ✅ Confirmar / rechazar / anular, depósitos sin reclamar y asignación, devolución excepcional
- ✅ Redes de depósito leídas del exchange (`fetch_deposit_networks`, `fetch_deposit_address`)
- ✅ REST `/api/fund/*` (18 endpoints) y páginas Mi saldo, Depósitos, Participantes y Ajustes del fondo
- ✅ (F4, 2026-10-23) Tablas `agent_pools`, `agent_settlements`, `unit_lots`, `allocation_orders` + CHECK de `ledger_entries` con `allocation` (migración `521b4d0aac1b`)
- ✅ Abrir un agente al fondo, cola de asignaciones, liquidación con vista previa y lotes; `FundCapitalPort` (1 % y drawdown sobre el capital del agente)
- ✅ Páginas Agentes del fondo (lista y detalle) y Mis agentes en Mi saldo (desde 2026-12-01 el detalle es la pestaña Fondo del agente y la lista vive en Resumen del fondo)
- ✅ (F5, 2026-10-23) Tablas `fee_schedules`, `commission_share_versions`, `redemption_requests`, `settlement_redemptions`, `commission_credits`, `payout_methods`, `withdrawal_requests`; columnas `redeemed_amount`, `units_redeemed`, `fees_total` en `agent_settlements`; CHECK de `ledger_entries` con `redemption`, `fee`, `commission`, `withdrawal` (migración `a159e69da372`)
- ✅ Dominio puro `commission.py` (`tiered_fee`, `split_commission`, `valid_tiers`, `valid_shares`) y salidas en `plan_settlement` (FIFO + permanencia)
- ✅ Salidas en cola aplicadas en la liquidación, comisión escalonada versionada, reparto versionado, medios de pago cifrados con espera de 48 h, retiros con pago manual (COP, tasa, referencia)
- ✅ Páginas Retiros y Comisiones; Mi saldo con Retirar, Sacar dinero, Retiros y Comisión
- ✅ (F6, 2026-10-23) Tabla `withdrawal_receipts` y borrado de las tablas de M10 (migración `ff5577d3faef`)
- ✅ Resumen del fondo con conciliación y ganancias por propietario o socio; mis ganancias y extracto CSV
- ✅ Comprobante del pago en la BD (validado por contenido)
- ✅ Avisos del fondo (`FundNotifier` → `FundNoticeService` en M9): campana, correo y Telegram
- ✅ M10 retirado (backend, frontend, tests y tablas)

## Decisiones de diseño

| Decisión | Motivo | Alternativa descartada |
|---|---|---|
| **El participante es el usuario**: sin tabla `participants`; el tipo (propietario, socio, inversor) sale de su rol | Menos tablas y sin datos duplicados; el % de comisión de cada propietario llega en F5, donde se usa | Tabla `participants` desde la F3 |
| **Libro mayor append-only** con buckets `pending` / `available` y monto con signo; el saldo es la suma | Cada peso se puede explicar; una corrección es otro asiento, nunca una edición | Columna de saldo que se actualiza |
| Índice único `(entry_type, ref_type, ref_id)` en `ledger_entries` | La BD impide acreditar dos veces la misma solicitud aunque falle la lógica | Confiar solo en el servicio |
| **Confirmar = UPDATE condicional primero, asiento después** (`DepositCreditor`, `update_if_status`) | El scheduler y un super admin pueden resolver la misma solicitud a la vez: solo uno gana y solo ese acredita | Leer y escribir sin condición |
| **Se acredita lo del exchange** (`credited_amount`), no lo declarado; diferencia > 1 % → revisión | El exchange es la fuente de verdad del dinero que entró | Acreditar lo declarado |
| Tope de confirmación automática **1.000 USDT** y vencimiento **72 h** (decisión del usuario, 2026-10-23), configurables | Lo chico entra solo; lo grande lo mira una persona | Todo manual · todo automático |
| **txid único en todo el fondo** y normalizado (hex de Tron/EVM a minúsculas, también con prefijo `0X`; base58 tal cual) | Nadie reclama dos veces el mismo depósito ni el de otra persona | Comparar sin normalizar |
| En billetera live **la dirección de depósito se lee del exchange**; en práctica se escribe a mano | Un error de tipeo mandaría dinero a una dirección ajena | Escribirla a mano siempre |
| Confirmar sin respaldo del exchange (o con otro monto) exige **nota**; rechazar exige **motivo** | Queda escrito por qué se acreditó o no; la persona lo ve | Decisiones sin explicación |
| **Devolución** solo de saldo pendiente de asignar, con motivo | Regla de negocio: no se retira dinero que no pasó por un agente; la devolución es la excepción | Devolver cualquier saldo |
| El socio puede depositar y anular **su** solicitud (`read_only_policy.py`) | Es solo lectura sobre el sistema, pero también es participante | Socio sin dinero propio |
| Máximo 10 solicitudes abiertas por persona | Evita llenar la cola de verificación | Sin límite |
| **Unidades por agente (NAV) + lotes** | Quien entra paga el valor del momento y no se queda con ganancias de otros; cada lote guarda costo y fecha (comisión y permanencia en F5) | Repartir cada operación por porcentajes |
| **Entradas solo en liquidación** (agente pausado, sin posiciones ni órdenes) y equity por **flujo de caja** de los fills nuevos | Saldo exacto sin valorar posiciones abiertas (decisión del usuario, 2026-10-23) | Entrar con el agente corriendo y marcar a mercado |
| El pool arranca en el **último fill** del bot (`last_fill_id`) | Lo que el agente operó antes (pruebas) no se reparte a nadie | Contar toda la historia del bot |
| **`FundCapitalPort`** en el dominio de bots; lo implementa `AgentCapitalService` y lo inyectan los providers de bots y orders (import diferido) | El 1 % y el drawdown usan el capital del agente sin que bots/orders importen el módulo fund (sin ciclos) | Importar fund desde bots |
| Flujo de caja con **funding** (2026-10-26): `CashFlow.net = ventas − compras − comisiones + funding` de `funding_payments` desde `last_funding_id`; al abrir un pool el cursor arranca en el funding de hoy | Con perpetuos a 1x el funding es dinero real que entra o sale del agente | Ignorarlo (la conciliación descuadraría) |
| Capital para el 1 % = equity liquidada + flujo desde entonces + lo abierto **a costo** | No depende del precio del momento; una pérdida reduce el tamaño de inmediato | Solo la equity liquidada (no ve las pérdidas) · marcar a mercado |
| **Lo abierto con signo** (`AgentCapitalService.open_cost`, 2026-12-09): suma `qty × avg_price` de las posiciones con `qty != 0`; un largo suma (activo) y un corto de perpetuo resta (deuda: la venta que lo abrió ya sumó esa caja al flujo) | Sin el signo, abrir un corto inflaría el capital del agente con el dinero de la venta y el 1 % crecería solo por abrirlo | Contar solo los largos (`qty > 0`, lo de antes) |
| **No se liquida con ninguna posición abierta**, larga o corta (`SettleAgentService`: `open_cost != 0`) | La liquidación necesita el agente plano para que el flujo de caja sea la equity real | Bloquear solo los largos (`> 0`): un corto abierto pasaba la liquidación con el dinero de la venta como si fuera ganancia |
| Agente sobre la billetera **sin pool = capital 0** (decisión del usuario) | Nadie arriesga el dinero de todos por fuera de la contabilidad del fondo | Que use el saldo libre de la billetera |
| Comisiones en la moneda base del par no se restan (ya se reflejan en lo que se vende); en otra moneda (BNB) se informan sin valorar | Evita restar dos veces; lo no valorado queda visible | Valorar BNB a precio de mercado |
| Liquidación con **UPDATE condicional** del pool (`last_fill_id` y liquidación anterior esperados) | Dos liquidaciones simultáneas no suman dos veces el resultado | Bloqueo pesimista |
| Bloqueo **equity sin dueño** (unidades en 0 y resultado ≠ 0) | Una orden manual sobre un agente sin participantes no se reparte a quien entra | Repartirlo a los que entran |
| **Comisión escalonada marginal** por tramos de retorno (ganancia ÷ costo del lote) | Ganar más nunca deja menos neto; se cobra sobre el costo de cada lote, así recuperar pérdidas no se cobra dos veces (equivale a la marca de agua) | Un solo % según el tramo alcanzado (salto) |
| Tabla de comisión y reparto **versionados**: cada cambio es una fila nueva y cada línea de salida guarda `fee_schedule_id` y `commission_version_id` | Cambiar la tabla no reescribe lo cobrado | Editar la tabla vigente |
| Salidas solo en liquidación; sale lo que cumple la permanencia y **el resto se queda** (decisión del usuario, 2026-10-23) | Saldo exacto sin romper la regla de permanencia; la persona ve lo pendiente | Rechazar la salida entera · esperar a que todo cumpla |
| Liquidar con salidas exige tabla de comisión y, si alguna paga comisión, reparto (`FUND_SETTLE_NO_FEE_SCHEDULE` / `_NO_COMMISSION_SHARES`) | Nadie sale sin que se le cobre lo acordado | Cobrar 0 si falta la tabla |
| Residuo del reparto al **de menor id** | La suma de las partes es exactamente la comisión | Perder centavos |
| Retiro: **el dinero se reserva al pedir** (disponible libre) y **sale del libro al pagar** (asiento `withdrawal`) | Un rechazo o una anulación no necesitan asiento de vuelta; no se puede pedir dos veces lo mismo | Asiento al pedir y contra-asiento al rechazar |
| Medios de pago **cifrados** (`CredentialsCipher.encrypt_dict`) y **48 h de espera** (`PAYOUT_METHOD_COOLDOWN_HOURS`); solo un super admin ve los datos completos y solo al pagar | Si alguien toma una sesión, no puede desviar un retiro a su cuenta de inmediato | Datos en claro · sin espera |
| **Retiros entre billeteras, sin bancos** (decisión del usuario, 2026-10-26): el medio de pago es una dirección cripto (`kind = crypto`: red, dirección, memo); `bank`/`nequi` solo quedan en filas viejas desactivadas | Motivo legal: el dinero solo se mueve de billetera a billetera | Seguir pagando en COP a banco o Nequi |
| **Redes de retiro = redes de depósito** (`fund_settings.deposit_networks`), con la comisión y el mínimo de Binance en live (`WithdrawNetworksReader`, mejor esfuerzo) | El super admin ya eligió por qué redes opera el fondo; una sola lista | Ajuste aparte para las redes de retiro |
| Dirección validada **por forma según la red** (EVM `0x`+40 hex, Tron `T`+33 base58, Solana base58, resto 20–128 sin espacios) | Un error de tipeo mandaría el dinero a una dirección ajena | Sin validar · validar contra un nodo de la red |
| **El super admin envía a mano desde Binance** y registra el txid; la API key sigue **sin permiso de retiro** y la app solo lee el historial (`fetch_withdrawals`) | Una API key filtrada no puede sacar dinero (R3) | Que la app ordene el retiro por API (exige permiso de retiro) |
| Al registrar, en live el envío debe estar **completado** (`FUND_WITHDRAWAL_TX_PENDING` / `_TX_FAILED`) y haber ido a la **dirección, red y memo** de la persona (`FUND_WITHDRAWAL_ADDRESS_MISMATCH`, sin override); si Binance no lo muestra o no responde, o enviado + comisión difiere > 1 % de lo pedido, solo con **nota** (recibido y comisión a mano) | El exchange es la fuente de verdad del dinero que salió; lo raro queda explicado | Registrar sin comprobar · bloquear siempre que Binance no responda |
| **Comisión de red a cargo de la persona**: del libro sale el monto pedido; recibe monto − comisión. Al pedir, el monto debe superar el mínimo y la comisión de la red | Decisión del usuario (2026-10-26); la conciliación cuadra sin asientos extra | Que la pague la plataforma |
| Redes de Binance comparadas con el **código unificado de ccxt** (`network_id_to_code`: `TRX` → `TRC20`) | El historial trae el id de Binance y las redes de `fetch_currencies` el código unificado | Comparar el texto tal cual |
| `txid` **UNIQUE** en `withdrawal_requests` y normalizado como en los depósitos (también `Internal transfer N` → `N`) | El mismo envío no paga dos retiros | Sin control |
| Sin doble aprobación de retiros por ahora (decisión del usuario) | Son dos propietarios; se puede añadir con un umbral | Doble firma desde el inicio |
| Comprobante = **referencia + nota** en F5; el **archivo** llegó en F6 (opcional desde el 2026-10-26: el txid es la prueba) | Primero el flujo de dinero, después los adjuntos | Subir el comprobante desde la F5 |
| Comprobante **en la BD** (`MEDIUMBLOB`, máx. 5 MB) y en JSON como base64 (decisión del usuario, 2026-10-23) | Entra en los respaldos de MySQL, sirve con varios servidores y no suma dependencias (`python-multipart`) | Carpeta en disco con subida multipart |
| El tipo del comprobante se valida por los **primeros bytes** (PDF / PNG / JPG), no por el nombre; el nombre se guarda sin rutas | Nadie sube un HTML o un ejecutable renombrado | Confiar en la extensión |
| Avisos: el fondo emite **eventos con código y datos** (`FundEvent`) y M9 arma los textos y los envía (`FundNoticeService`) | Los servicios no definen textos de UI (regla del repo); un solo sitio para los mensajes | Textos en los servicios del fondo |
| Avisos **después del commit**; un error al avisar se registra y no rompe el caso de uso | Nunca se avisa de algo que no quedó guardado | Avisar dentro de la transacción |
| Telegram solo al **chat de la persona**; sin chat vinculado, no hay Telegram | Los avisos traen montos de una persona: nunca al chat por defecto de [M12](M12-NOTIFICATIONS.md) | Usar `TelegramChannel`, que cae al chat general |
| Conciliación con el capital de los agentes **a costo** y la billetera **a mercado** | Es exacta cuando los agentes están liquidados y sin posiciones; la diferencia restante explica lo abierto | Marcar a mercado las posiciones de cada agente |
| M10 se borra **sin migrar datos** (decisión del usuario: BD de desarrollo) | El fondo común cubre inversores, comisiones y aportes | Migrar a asientos de apertura |
| El socio puede pedir salidas y retiros **suyos** y gestionar sus medios de pago (`read_only_policy.py`) | Solo lectura sobre el sistema, pero también es participante | Socio sin dinero propio |
| **Solo agentes reales en el fondo** (2026-10-26; sandbox desde 2026-12-01): un agente demo (`paper`) o sandbox (`sandbox`, testnet) tiene su propia cuenta interna, así que nunca cumple `bot.account_id == billetera` y no aparece al abrir un agente al fondo. La billetera se asegura sola al resolverla (`WalletContextResolver` recibe `ensure_wallet`) | Los demo simulan con un monto propio y no deben tocar el dinero de nadie | Exigir `mode == live` aparte (equivalente: todo real está sobre la billetera) |

## Avance

| Métrica | Valor | Evidencia |
|---|---|---|
| Alcance del plan | **6 de 6** | Libro mayor, depósitos verificados, agentes del fondo, liquidación, salidas, comisión escalonada, retiros, resumen con conciliación, avisos y comprobantes |
| Madurez | **≈ 75 %** | Funcionalidad 95 · Tests 30 · Seguridad 85 · Operación 80 |

- **Funcionalidad (95):** el ciclo completo del dinero funciona (depósito → asignación → liquidación → salida con comisión → retiro pagado con comprobante), con resumen y conciliación para los propietarios y avisos. Falta probarlo de punta a punta en paper y en testnet.
- **Tests (30):** la lógica de dinero (verificación, carrera de confirmación, validaciones, devolución; F4: flujo de caja, plan de liquidación, capital del agente, bloqueos y conflicto; F5: tramos, pérdida, límites, reparto con residuo, FIFO con permanencia, retiros y espera del medio de pago; F6: conciliación, ganancias por persona, comprobantes y avisos) se verificó con dobles de prueba en scripts, sin archivo de test en `tests/`.
- **Seguridad (85):** UPDATE condicional + índice único contra doble acreditación, txid único, dirección leída del exchange, roles (staff ve, super admin decide, inversor solo lo suyo), sin saldo total de la billetera para el inversor.
- **Operación (80):** verificación automática en el scheduler, avisos a cada persona y a los super admin, conciliación a la vista; las salidas y los retiros siguen esperando a que un super admin liquide o pague.

## Posibles mejoras

| Prioridad | Mejora | Esfuerzo |
|---|---|---|
| Baja | Quitar las ramas de "billetera de práctica" (`WalletContext.is_live` falso: redes escritas a mano, depósitos y retiros confirmados sin el exchange) en depósitos, redes y retiros, y el `is_live` de sus respuestas y del front: desde el 2026-10-26 la billetera siempre es live y nunca se activan | S |
| Alta | Aviso automático y bloqueo de pagos de retiros cuando la conciliación es negativa (R8) | S |
| Alta | Exigir API key de la billetera sin permiso de retiro y con lista blanca de IP (R3) | S |
| Alta | Tests unitarios de `tiered_fee`, `split_commission`, `plan_settlement` con salidas, `WithdrawalService`, `VerifyDepositsService`, `DepositCreditor`, `normalize_txid` | M |
| Media | Doble aprobación de retiros sobre un umbral (los dos super admin) (R5) | M |
| Media | Avisar a los dos super admin de cada cambio de la tabla de comisión o del reparto (R4) | S |
| Media | Test que compruebe el 403 del socio en todas las rutas de escritura (R13) | S |
| Baja | Calendario de liquidaciones (p. ej. el día 1 de cada mes) visible para los inversores (R6) | S |
| Media | Prueba de punta a punta del fondo (desde el 2026-12-01 ya no hay modo testnet del fondo: `LIVE_USE_SANDBOX` se quitó y los agentes sandbox no entran al fondo; hacerla en producción con montos mínimos) (plan: invitar, depositar, asignar, operar, liquidar con salida, pagar, conciliar ≈ 0, revisar socio e inversor) | M |
| Media | Conciliación con las posiciones abiertas a precio de mercado (hoy a costo) | M |
| Baja | Preferencias de avisos por persona (canal y tipos) | S |
| Baja | Registrar direcciones de origen por persona para detectar envíos de terceros | M |
| Media | Comprobar en el depósito que la red que reporta Binance sea la registrada | S |
| Baja | Guardar la red de la dirección de retiro sin cifrar (hoy el front la lee del resumen enmascarado) | S |

## Fuera de alcance y pendientes conocidos

- eToro u otros brokers sin ccxt (necesitan un adaptador propio de `WalletGateway`).
- Depósitos y retiros en fiat (solo USDT entre billeteras; sin bancos por decisión legal del 2026-10-26).
- Retiros ordenados por la app vía API (exigen API key con permiso de retiro): los envía un super admin desde Binance.

## Detalle técnico

### Tablas en BD
| Tabla | Nota |
|---|---|
| `fund_settings` | Una fila (CHECK `id = 1`): `min_hold_days` (0–365, default 30), `deposit_auto_confirm_max` (DECIMAL, default 1000), `deposit_request_ttl_hours` (1–720, default 72), `deposit_networks` JSON `[{network, name, address, tag}]`, `updated_by_user_id` |
| `ledger_entries` | `user_id`, `entry_type` (CHECK `deposit`\|`refund`\|`allocation`\|`redemption`\|`fee`\|`commission`\|`withdrawal`), `bucket` (`pending`\|`available`), `amount` con signo (CHECK ≠ 0), `asset`, `ref_type`/`ref_id` (UNIQUE con `entry_type`), `bot_id` (F4), `description`, `created_by_user_id` (NULL = sistema); índice `(user_id, created_at)` |
| `agent_pools` | `bot_id` (UNIQUE), `asset`, `equity`, `units` (≥ 0), `last_fill_id` (último fill contabilizado), `last_funding_id` (último funding de perpetuos contabilizado, 2026-10-26), `last_settlement_id` (sin FK), `created_by_user_id` |
| `agent_settlements` | `pool_id`, `bot_id`, `previous_equity`, `trading_result`, `equity_before`, `units_before`, `nav`, `allocated_amount`, `units_issued`, `equity_after`, `units_after`, `last_fill_id`, `fills_count`, `unvalued_fees` JSON, `note`, `settled_at`; índice `(pool_id, settled_at)` |
| `unit_lots` | `pool_id`, `user_id`, `units` (> 0), `units_remaining` (0 ≤ x ≤ units), `cost` (> 0), `nav_at_entry`, `settlement_id`, `acquired_at`; índices `(pool_id, acquired_at)` y `(user_id, acquired_at)` |
| `allocation_orders` | `pool_id`, `user_id`, `amount` (> 0), `source_bucket` (`pending`\|`available`), `status` (`queued`\|`applied`\|`canceled`), `note`, `settlement_id`, `created_by_user_id`, `resolved_at` |
| `agent_settlements` (F5) | + `redeemed_amount`, `units_redeemed`, `fees_total` (default 0); + `funding_total` (2026-10-26) |
| `fee_schedules` | `tiers` JSON `[{from_return, rate}]` en fracción (el primero desde 0, crecientes, tasa 0–1, máx. 10), `note`, `created_by_user_id`; la vigente es la última |
| `commission_share_versions` | `shares` JSON `[{user_id, pct}]` en fracción (suman 1, solo super admin y socios), `note`; la vigente es la última |
| `redemption_requests` | `pool_id`, `user_id`, `amount` (NULL = todo; > 0), `status` (`queued`\|`applied`\|`canceled`), `note`, `settlement_id`, `created_by_user_id`, `resolved_at`; una en cola por persona y agente |
| `settlement_redemptions` | Lo que salió: `units`, `value`, `cost`, `gain`, `return_pct` (fracción), `fee`, `net`, `pending_amount`, `fee_schedule_id`, `commission_version_id`, `breakdown` JSON por tramo |
| `commission_credits` | `settlement_redemption_id`, `user_id`, `amount` (> 0): la parte de cada propietario |
| `payout_methods` | `user_id`, `kind` (`crypto`; `bank`\|`nequi` solo históricos), `label`, `masked` (`RED · dirección abreviada`), `enc_details` (Fernet: `network`, `address`, `memo`), `usable_from` (creación + 48 h), `is_active`; máx. 5 activos |
| `withdrawal_requests` | `user_id`, `amount` (> 0, lo que sale del libro), `payout_method_id`, `status` (`requested`\|`paid`\|`rejected`\|`canceled`), `txid` (UNIQUE), `network`, `sent_amount` (lo que recibió), `network_fee`, `exchange_withdrawal_id`, `resolution_note`, `resolved_by_user_id`, `resolved_at`; máx. 5 abiertos por persona (migración `3e1b7c9d2a54` quitó `paid_cop_amount`, `cop_rate`, `payment_reference`) |
| `withdrawal_receipts` (F6) | `withdrawal_request_id` (UNIQUE), `filename`, `content_type` (CHECK pdf/png/jpeg), `size_bytes` (CHECK 1–5 MB), `content` `MEDIUMBLOB`, `uploaded_by_user_id`, `created_at` |
| `deposit_requests` | `user_id`, `asset`, `network`, `txid` (UNIQUE), `declared_amount` (> 0), `credited_amount`, `address_from`, `exchange_deposit_id`, `exchange_status`, `status` (`pending`\|`review`\|`confirmed`\|`rejected`\|`expired`\|`canceled`), `review_reason` (`amount_mismatch`\|`over_threshold`\|`exchange_failed`\|`wrong_asset`), `resolved_by_user_id` (NULL en confirmación automática), `resolved_at`, `resolution_note`, `expires_at`; índices `(status, created_at)` y `(user_id, created_at)` |

### Código (`app/modules/fund/`)
| Capa | Archivos |
|---|---|
| domain | `fund_settings_entity.py`, `ledger_entry_entity.py`, `deposit_request_entity.py`, `agent_pool_entity.py` (F4), `settlement.py` (F4: `cash_flow`, `plan_settlement`, puros; F5: `waiting_redemptions`, salidas FIFO), `commission.py` (F5: `tiered_fee`, `split_commission`), `withdrawal_entity.py` (F5: `PayoutMethod`, `WithdrawalRequest`, `mask_payout`; F6: `WithdrawalReceipt`, `detect_receipt_type`, `decode_receipt`, `clean_receipt_name`), `fund_notifier.py` (F6: `FundEvent`, `FundNotifier`, `NullFundNotifier` y los códigos), `fund_repositories.py`, `payout_repositories.py` (contratos) |
| infrastructure | `fund_models.py`, `fund_repositories_impl.py`, `agent_pool_models.py`, `agent_pool_repositories_impl.py`, `payout_models.py`, `payout_repositories_impl.py` (F5; `UnitLotRepository.consume` condicional) (fechas con `ensure_aware_utc`; `update_if_status` y `update_settled` condicionales) |
| services | `wallet_context.py` (billetera de M4) · `settings/` (`FundSettingsService`, `DepositNetworksService`) · `deposits/` (`CreateDepositRequestService`, `ResolveDepositRequestService`, `VerifyDepositsService`, `UnclaimedDepositsService`, `deposit_crediting.DepositCreditor`) · `ledger/` (`FundLedgerService`) · `pools/` (`AgentCapitalService` = `FundCapitalPort`, `AgentPoolsService`, `AllocationService`, `SettleAgentService`, `ParticipationsService`, `AgentInfoReader`, F5: `RedemptionService`) · `fees/` (F5: `FeeScheduleService`, `CommissionSharesService`) · `payouts/` (F5: `PayoutMethodsService`, `WithdrawalService`; F6: comprobantes; 2026-10-26: `WithdrawNetworksReader`, `WithdrawalService.lookup` y `WithdrawalCheck`) · `overview/` (F6: `FundOverviewService` con `ParticipantSummary`) · `deposits/deposit_events.py` (F6) |
| providers | `fund_provider.py` → `FundServiceFactory` (usa repos de M1, M4, M7, M8 y `CcxtWalletGateway`) y `build_fund_capital(session)` para bots/orders |
| rest | `error_messages.py` (incluye los `WALLET_*` de M4), `schemas.py`, `serializers.py`, `settings/routes.py`, `deposits/routes.py`, `ledger/routes.py`, `pools/routes.py`, `fees/routes.py` (F5), `payouts/routes.py` (F5), `overview/routes.py` (F6) |

Gateway ([M4](M04-ACCOUNTS-PORTFOLIO.md)): `WalletGateway.fetch_deposits`, `fetch_deposit_networks` (`fetch_currencies`), `fetch_deposit_address`; desde el 2026-10-26 `fetch_withdraw_networks` (comisión y mínimo) y `fetch_withdrawals` (`ExchangeWithdrawal`, solo lectura). Scheduler: `verify_fund_deposits()` corre justo después de `sync_platform_wallet()` cada `WALLET_SYNC_INTERVAL_SECONDS`.

### Endpoints REST
| Método | Ruta | Auth | Nota |
|---|---|---|---|
| GET | `/api/fund/settings` | staff | Ajustes completos |
| PUT | `/api/fund/settings` | super admin | Permanencia, tope y vencimiento |
| GET | `/api/fund/settings/networks/available` | super admin | Redes del exchange (`is_live`) |
| PUT | `/api/fund/settings/networks` | super admin | En live la dirección se lee del exchange |
| GET | `/api/fund/deposits/info` | sesión | Moneda, redes con dirección y permanencia |
| POST | `/api/fund/deposits` | sesión (incl. socio) | `{network, txid, amount}`; 409 `FUND_DEPOSIT_TXID_TAKEN` / `FUND_DEPOSIT_TOO_MANY_OPEN` / `FUND_WALLET_NOT_CONFIGURED` |
| GET | `/api/fund/deposits` | sesión | Paginado; propias, o todas para el staff (`user_id`, `status`) |
| POST | `/api/fund/deposits/{id}/cancel` | dueño (incl. socio) | Solo `pending` |
| POST | `/api/fund/deposits/{id}/confirm` | super admin | `{amount?, note?}`; nota obligatoria sin respaldo del exchange |
| POST | `/api/fund/deposits/{id}/reject` | super admin | `{note}` |
| POST | `/api/fund/deposits/verify` | super admin | Resumen `{checked, confirmed, review, expired, waiting}` |
| GET | `/api/fund/deposits/unclaimed` | staff | Últimos 30 días, estado `ok`, sin solicitud |
| POST | `/api/fund/deposits/unclaimed/assign` | super admin | `{txid, user_id, note}` |
| GET | `/api/fund/me/balances` · `/api/fund/me/ledger` | sesión | Lo propio |
| GET | `/api/fund/participants` · `/api/fund/participants/{id}/ledger` | staff | |
| POST | `/api/fund/participants/{id}/refunds` | super admin | `{amount, reason}`; 409 `FUND_REFUND_EXCEEDS_PENDING` |
| POST | `/api/fund/agents` | super admin | `{bot_id}`; 422 `FUND_BOT_NOT_ON_WALLET` / `FUND_BOT_WRONG_QUOTE`, 409 `FUND_POOL_EXISTS` |
| GET | `/api/fund/agents/by-bot/{bot_id}` | staff | `{pool, can_open, open_block_msg}`: el detalle del pool del agente o, sin pool, si se puede abrir (pestaña Fondo del agente; `AgentPoolsService.by_bot`, 2026-12-01) |
| GET | `/api/fund/agents/{pool_id}` | staff | + `participants_detail`, `queued`, `settlements` |
| POST | `/api/fund/agents/{pool_id}/allocations` | super admin | `{user_id, amount, source_bucket}`; 409 `FUND_ALLOCATION_EXCEEDS_BALANCE` |
| POST | `/api/fund/allocations/{id}/cancel` | super admin | Solo `queued` |
| GET | `/api/fund/agents/{pool_id}/settlement-preview` | staff | Plan + `blockers` y `blocker_messages` |
| POST | `/api/fund/agents/{pool_id}/settle` | super admin | `{note?}`; 409 con el primer bloqueo (`FUND_SETTLE_BOT_RUNNING` / `_OPEN_POSITIONS` / `_OPEN_ORDERS` / `_ORPHAN_EQUITY` / `_NEGATIVE_EQUITY`) o `FUND_SETTLE_CONFLICT` |
| GET | `/api/fund/me/participations` | sesión | En qué agentes está mi dinero y cuánto vale |
| POST | `/api/fund/redemptions` | sesión (incl. socio) | `{pool_id, amount?}` (sin monto = todo); un super admin puede mandar `user_id`; 409 `FUND_REDEMPTION_NO_UNITS` / `_ALREADY_QUEUED` |
| POST | `/api/fund/redemptions/{id}/cancel` | dueño o super admin | Solo `queued` |
| GET | `/api/fund/me/redemptions` | sesión | `{queued, history, lines, agents}` (`agents` = `pool_id` → agente) |
| GET | `/api/fund/fees` | sesión | Tabla vigente (porcentajes en %) |
| GET | `/api/fund/fees/history` | staff | Versiones |
| POST | `/api/fund/fees` | super admin | `{tiers: [{from_return_pct, rate_pct}], note?}`; 422 `FUND_FEE_INVALID_TIERS` |
| GET | `/api/fund/commission-shares` | staff | `{current, history}` |
| PUT | `/api/fund/commission-shares` | super admin | `{shares: [{user_id, pct}], note?}`; 422 `FUND_SHARES_INVALID` / `FUND_SHARES_NOT_OWNER` |
| GET | `/api/fund/commissions` | staff | Comisiones recibidas por persona |
| GET | `/api/fund/me/commissions` | sesión | Mis comisiones recibidas |
| GET | `/api/fund/withdrawals/networks` | sesión | `{asset, is_live, networks: [{network, name, fee, min_amount, enabled}]}` |
| GET · POST | `/api/fund/me/payout-methods` | sesión (incl. socio) | Enmascarados · crear `{label, network, address, memo?}`; 422 `FUND_PAYOUT_INVALID_NETWORK` / `_INVALID_ADDRESS` |
| POST | `/api/fund/me/payout-methods/{id}/deactivate` | dueño | |
| GET | `/api/fund/me/withdrawable` | sesión | Disponible libre |
| POST | `/api/fund/withdrawals` | sesión (incl. socio) | `{amount, payout_method_id}`; 409 `FUND_PAYOUT_COOLING_DOWN` / `FUND_WITHDRAWAL_EXCEEDS_AVAILABLE` / `_TOO_MANY_OPEN`, 422 `FUND_WITHDRAWAL_BELOW_NETWORK_MIN` |
| GET | `/api/fund/withdrawals` | sesión | Paginado; propios, o todos para el staff (`user_id`, `status`) |
| POST | `/api/fund/withdrawals/{id}/cancel` | dueño (incl. socio) | Solo `requested` |
| GET | `/api/fund/withdrawals/{id}/payout-details` | super admin | Red, dirección y memo descifrados |
| POST | `/api/fund/withdrawals/{id}/lookup` | super admin | `{txid}` → `WithdrawalCheck` (`found`, `status`, `sent_amount`, `network_fee`, `address_matches`, `amount_matches`, `exchange_error`, `explorer_url`); no cambia nada |
| POST | `/api/fund/withdrawals/{id}/pay` | super admin | `{txid, sent_amount?, network_fee?, note?, receipt?}` → asiento `withdrawal`; 409 `FUND_WITHDRAWAL_TX_PENDING` / `_TX_FAILED` / `_ADDRESS_MISMATCH` / `_TX_NOT_FOUND` / `_TXID_TAKEN`, 422 `_INVALID_TXID` / `_PAYMENT_NOTE_REQUIRED` / `_INVALID_PAYMENT` |
| POST | `/api/fund/withdrawals/{id}/reject` | super admin | `{note}` |
| PUT | `/api/fund/withdrawals/{id}/receipt` | super admin | `{filename, data_base64}` (solo pagados); 422 `FUND_RECEIPT_INVALID` / `_TOO_LARGE`, 409 `FUND_RECEIPT_NOT_PAID`. `pay` acepta también `receipt` |
| GET | `/api/fund/withdrawals/{id}/receipt` | dueño o staff | `{filename, content_type, size_bytes, data_base64}`; 404 `FUND_RECEIPT_NOT_FOUND` |
| GET | `/api/fund/overview` | staff | Billetera, agentes, saldos, retiros y depósitos por resolver, `accounted`, `difference`, `owners` |
| GET | `/api/fund/me/summary` | sesión | Mis ganancias (`realized_gain`, `fees_paid`, `unrealized_gain`, `commissions`, `total_earned`) |

### Frontend (`frontend/src/modules/fund/`)
- `api/fund.api.ts`; `hooks/use-fund-queries.ts` (relee cada 60 s), `hooks/use-fund-mutations.ts`; `lib/fund-labels.ts`, `lib/fund-forms.ts`.
- Componentes: `copy-text`, `deposit-instructions`, `deposit-form-dialog`, `deposit-requests-table`, `ledger-table`, `deposit-decision-dialogs` (confirmar, rechazar, anular), `assign-unclaimed-dialog`, `refund-dialog`, `fund-settings-form`, `deposit-networks-dialog`.
- Páginas: `my-fund.tsx`, `admin-deposits.tsx`, `admin-participants.tsx`, `admin-fund-settings.tsx`; `components/pool-panel.tsx` (`PoolPanel`, lo usa `bots/components/agent-fund-tab.tsx`); rutas `routes/_app/my-fund.lazy.tsx`, `routes/_app/admin/{deposits,participants,fund-settings}.lazy.tsx` y `routes/_app/admin/fund-agents/{index,$poolId}.tsx` (solo redirigen a `/admin/fund` desde 2026-12-01; fuera `admin-fund-agents.tsx`, `admin-fund-agent-detail.tsx` y `open-pool-dialog.tsx`). Fuera también `GET /api/fund/agents` y `GET /api/fund/agents/eligible` (y `AgentPoolsService.eligible()`): la lista de agentes sale de `GET /api/fund/overview` y si un agente se puede abrir lo dice `by-bot`.
- F4: `hooks/use-fund-pools-queries.ts`, `hooks/use-fund-pools-mutations.ts`; componentes `open-pool-dialog`, `queue-allocation-dialog`, `settle-agent-dialog`, `participations-table`.
- F5: `api/fund-payouts.api.ts`, `hooks/use-fund-payouts-queries.ts` (los datos del medio de pago con `gcTime: 0`), `hooks/use-fund-payouts-mutations.ts`, `lib/fund-payouts-labels.ts`; componentes `redemption-dialog`, `redemptions-tables`, `fee-tables`, `fee-schedule-dialog`, `commission-shares-dialog`, `payout-method-dialog`, `payout-methods-table`, `withdrawal-dialog`, `withdrawals-table`, `withdrawal-decision-dialogs` (pagar, rechazar, anular); páginas `admin-withdrawals.tsx`, `admin-commissions.tsx` (rutas `routes/_app/admin/{withdrawals,commissions}.lazy.tsx`).
- F6: `api/fund-overview.api.ts` (resumen, mis ganancias, comprobante, libro completo para el CSV), `hooks/use-fund-overview-queries.ts`, `lib/fund-files.ts` (archivo → base64, descarga del comprobante, CSV con `;` y BOM), componente `receipt-controls` (campo, descarga, adjuntar); página `admin-fund-overview.tsx` (ruta `routes/_app/admin/fund.lazy.tsx`).

### Avisos (M9)
- `app/modules/alerts/channels/fund_messages.py`: textos por código (`fund_notice`).
- `app/modules/alerts/services/notifications/fund_notice_service.py`: guarda en `alert_events` (sin regla, con `user_id`), un commit propio; correo con la plantilla `fund_notice.html` (`FUND_NOTICE_TEMPLATE`) en segundo plano y Telegram con `telegram_api` al `telegram_chat_id` de la persona.
- `app/modules/alerts/providers/fund_notice_provider.py` → `build_fund_notifier(session)`, que `FundServiceFactory._notifier()` importa en diferido.

## Gotchas críticos

- **Billetera de práctica:** no hay exchange, así que los depósitos nunca se verifican solos (solo vencen): se confirman a mano con nota.
- **`ledger_entries.entry_type`** tiene CHECK con los tipos de la F3: al añadir tipos (F4/F5) hay que ampliar el CHECK a mano en la migración (autogenerate no detecta cambios de CHECK en tablas existentes).
- **Fechas:** MySQL devuelve `TIMESTAMP` sin zona; los repos del fondo y de la billetera las marcan como UTC (`ensure_aware_utc`) para compararlas con `utc_now()` y para que el front no las lea como hora local. Desde el 2026-10-23 toda la API serializa con `to_iso_utc()` (también lo anterior a la F2) y el front pinta en hora de Colombia: resuelto el desfase de 5 h.
- **Agentes de la billetera sin pool no generan señales** (`AGENT_NO_FUND_CAPITAL`): hay que abrirlos al fondo, asignarles dinero y liquidarlos una vez.
- **Órdenes manuales** sobre un agente del fondo cuentan en su resultado; sobre uno sin participantes bloquean la liquidación (equity sin dueño).
- **Comisión en la moneda base del par** (Binance sin BNB cobra la compra en BTC): la posición puede quedar con un residuo que bloquea la liquidación por "posición abierta".
- **Cortos y liquidación (2026-12-09):** un agente con un corto abierto no se liquida ("posición abierta"), igual que con un largo; hay que cerrarlo antes. Mientras está abierto, el capital del agente = flujo (con el dinero de la venta) − costo del corto: no crece por abrirlo. Lo mismo aplica a la conciliación: el corto se cuenta a costo, no a mercado.
- **Porcentajes en la API:** la BD guarda fracciones (0,5 = 50 %); la API los manda en % con `_pct`, que usa `format(..., "f")` porque `Decimal.normalize()` deja exponentes (`2E+2`) que la UI no entiende.
- **Liquidar con salidas en cola sin tabla de comisión o sin reparto** queda bloqueado: primero publicar ambos en Comisiones.
- **Dirección de retiro nueva:** 48 h sin poder usarla; conviene registrarla antes de pedir la salida.
- **Redes de retiro vacías:** salen de las redes de depósito; sin redes configuradas en Ajustes del fondo nadie puede registrar una dirección.
- **Retiros viejos de banco/Nequi** (antes del 2026-10-26): la migración `3e1b7c9d2a54` anuló los que estaban por pagar y desactivó esos medios; los pagados conservan su asiento pero perdieron COP, tasa y referencia (BD de desarrollo).
- **Comisión de red de Binance:** el historial puede reportar `amount` como lo que recibe el destino; la regla compara enviado + comisión con lo pedido (tolerancia 1 %). Verificarlo en la primera prueba real con un retiro chico.
- **Las tablas sin modelo ORM no salen en autogenerate** (`env.py` las ignora): por eso los DROP de M10 se escribieron a mano en `ff5577d3faef`.
- **Comprobantes en base64:** un archivo de 5 MB viaja como ~7 MB de JSON; el middleware de auditoría no guarda cuerpos de más de 10 KB, así que no queda en `audit_logs`.
- **Migraciones y FK:** en `downgrade()` no borrar con `drop_index` un índice que use una FK (MySQL 1553); borrar la tabla directamente.
- **`GET /api/fund/fees` sin tabla publicada** responde `data: []`, no `null` (el envelope normaliza `None` a `[]`). Un `[]` es verdadero en JS: Comisiones y Mi saldo intentaban pintar `[].tiers` y la página se caía (`Cannot read properties of undefined (reading 'map')`). `getFeeSchedule` (`fund-payouts.api.ts`) lo convierte a `null`. Cualquier endpoint nuevo que devuelva "un objeto o nada" necesita lo mismo, o envolverlo como `{current: ...}` (ver `/fund/commission-shares`).

## Tests

- Ajustado `tests/bots/test_generate_signal_service.py` (`analyze` recibe `capital`).
- Quitado `tests/billing/` (M10).
- Sin archivos en `tests/fund/`. Verificación manual con dobles de prueba (script fuera del repo): normalización de txid, confirmación automática, revisión por monto y por tope, vencimiento, carrera de confirmación, validaciones al crear, nota obligatoria y límite de la devolución.

## Riesgos y problemas conocidos

Riesgos del negocio y de la operación del fondo (los problemas técnicos puntuales están en [Gotchas críticos](#gotchas-críticos)). Revisado el 2026-10-23.

| # | Riesgo | Impacto | Mitigación hoy | Qué falta |
|---|---|---|---|---|
| R1 | **Legal**: administrar dinero de terceros con comisión de desempeño es actividad regulada (SFC en Colombia y en la mayoría de países) | Crítico | Ninguna en el código | Validarlo con un abogado y tener contrato (tabla de comisión, permanencia, cómo se piden los retiros) **antes** de recibir dinero de terceros |
| R2 | **Concentración**: todo el dinero está en una sola billetera de un solo exchange (hackeo, quiebra, congelamiento de la cuenta, cambio de reglas del exchange) | Crítico | Ninguna: es una decisión de diseño | Definir un tope de dinero en el exchange, tener el resto fuera y avisarlo a los inversores |
| R3 | **API key de la billetera filtrada** | Alto | Credenciales cifradas (Fernet); recomendación de API key sin permiso de retiro ([M4](M04-ACCOUNTS-PORTFOLIO.md)) | Exigir (no solo recomendar) API key **sin retiro** y con **lista blanca de IP**; `CREDENTIALS_SECRET_KEY` propia en producción |
| R4 | **Cuenta de super admin tomada**: quien entra puede pagar retiros, cambiar la tabla de comisión o el reparto | Alto | Login solo por código OTP al correo, una sesión por persona, auditoría, 48 h de espera para medios de pago nuevos | **2FA** para super admin ([M1](M01-AUTH.md), mejora); avisar a los dos super admin de cada cambio de comisión o reparto |
| R5 | **Error humano al enviar un retiro** (dirección, red o monto equivocados) | Alto | Dirección, red, memo y monto para copiar; el txid se comprueba contra Binance y se bloquea si fue a otra dirección o red; comprobante opcional | **Doble aprobación** sobre un umbral (los dos super admin); lista blanca de direcciones de retiro en Binance |
| R6 | **Retiros que se demoran**: solo se sale en una liquidación, y no se puede liquidar con el agente corriendo, con posiciones abiertas o con un residuo de comisión en BTC | Medio | La persona ve su salida "esperando la liquidación"; el bloqueo se explica en la vista previa | **Calendario de liquidaciones** publicado; política de qué pasa si un agente no queda plano |
| R7 | **Una liquidación detiene el agente para todos** | Medio | Se hace a propósito para que el saldo sea exacto | Liquidar en horario de poco mercado y avisar antes |
| R8 | **Conciliación negativa (falta dinero) sin alarma**: solo se ve si alguien abre el Resumen del fondo | Alto | La página la marca en rojo con las causas probables | Aviso automático (M9) a los super admin cuando la diferencia pase de un umbral; bloquear pagos de retiros mientras sea negativa |
| R9 | **Conciliación aproximada con posiciones abiertas** (capital de los agentes a costo, billetera a mercado) | Bajo | Se explica en la página; es exacta con todo liquidado y plano | Valorar las posiciones abiertas a mercado |
| R10 | **Comisiones del exchange en otra moneda (BNB)** no se restan del resultado del agente | Medio | Se informan en la vista previa de la liquidación | Desactivar "pagar comisiones con BNB" en la billetera (recomendado) o valorarlas a precio de mercado |
| R11 | **El scheduler corre dentro de la API**: si la API se cae o se reinicia, se dejan de verificar depósitos y de sincronizar la billetera | Medio | Lock de MySQL (un solo líder); "Verificar ahora" manual | Proceso aparte para el scheduler y una alerta si deja de correr ([M2](M02-MARKET-DATA.md)) |
| R12 | **Lógica de dinero sin tests en el repo**: comisión, reparto, liquidación, retiros y conciliación se verificaron solo con scripts y dobles de prueba | Alto | Verificación manual por fase; UPDATE condicionales e índices únicos contra doble cobro | Tests unitarios en `tests/fund/` y la prueba de punta a punta en paper y testnet |
| R13 | **Permisos del socio por lista de excepciones** (`read_only_policy.py`): un endpoint de escritura nuevo queda bloqueado para él, pero uno mal clasificado como suyo le daría acceso | Medio | El socio recibe 403 en toda escritura que no esté en la lista; las rutas de dinero exigen además `super_admin_required` | Test que recorra todas las rutas de escritura y compruebe el 403 del socio |
| R14 | **Privacidad**: los avisos por correo y Telegram llevan montos de la persona | Bajo | Telegram solo al chat de la persona, nunca al general | Preferencias de avisos por persona; no incluir montos si la persona lo pide |
| R15 | **Fechas del código anterior a la F2 sin zona** (posible desfase de 5 h en pantalla) | Bajo | Los repos del fondo y de la billetera marcan UTC | Revisar los serializadores del resto de módulos |
| R16 | **La BD crece con los comprobantes** (hasta 5 MB cada uno) | Bajo | Límite de 5 MB y uno por retiro | Vigilar el tamaño de los respaldos; si crece mucho, pasar a almacenamiento de objetos |
| R17 | **Un txid reclamado por quien no envió el dinero** | Medio | El txid es único (el primero que lo registra) y el super admin ve `address_from`; lo grande va a revisión manual | Registrar las direcciones de origen de cada persona (mejora) |
| R18 | **Rendimiento**: el sistema no garantiza ganancias; un agente puede perder | Alto | Regla del 1 %, R/R mínimo 2:1, filtro de régimen, drawdown máximo, kill switch ([M8](M08-ORDERS-EXECUTION.md)) | Historial verificable de 3 a 6 meses en paper antes de recibir dinero de terceros |

## Antes de recibir dinero real de terceros

Lista de verificación (todo debe estar en ✅ antes del primer depósito de un inversor):

- [ ] **Abogado**: validar la figura legal y firmar contrato con cada inversor (R1).
- [ ] **Prueba de punta a punta en la testnet de Binance**: invitar socio e inversor → depósito confirmado → asignar a un agente → operar → pausar sin posiciones → liquidar con una salida pedida → comprobar comisión, reparto y neto → pagar el retiro con comprobante → conciliación ≈ 0 → entrar como socio (sin botones, la API responde 403) y como inversor (no ve el total de la billetera).
- [ ] **Testnet** de la billetera y de las órdenes (`docs/TESTNET.md`, `scripts/testnet_check.py`): saldo Spot + Funding, depósitos y órdenes reales de prueba.
- [ ] **API key de la billetera** sin permiso de retiro, con lista blanca de IP y lectura de Funding (R3).
- [ ] **"Pagar comisiones con BNB" desactivado** en la billetera (R10).
- [ ] **`CREDENTIALS_SECRET_KEY`** propia y respaldada fuera del servidor (sin ella no se pueden leer las API keys ni los medios de pago).
- [ ] **2FA** para los super admin o, como mínimo, correo de cada super admin con 2FA del proveedor (R4).
- [ ] **Tabla de comisión y reparto publicados** en Comisiones (sin ellos no se puede liquidar con salidas).
- [ ] **Calendario de liquidaciones** acordado y comunicado a los inversores (R6).
- [ ] **Tope de dinero en el exchange** y plan si el exchange falla (R2).
- [ ] **Respaldos de MySQL** automáticos y probados (el libro mayor y los comprobantes viven ahí).
- [ ] **Historial como agente demo** de 3 a 6 meses de las estrategias que recibirán dinero (R18).

## Historial

- **2026-10-22** — Plan del fondo común aprobado (6 fases). F1: roles super admin / socio / inversor ([M1](M01-AUTH.md)).
- **2026-10-23** — F2: billetera única de la plataforma ([M4](M04-ACCOUNTS-PORTFOLIO.md)).
- **2026-10-23** — **F3: módulo `fund`**: ajustes del fondo, libro mayor append-only, depósitos verificados contra el exchange (automático hasta 1.000 USDT, vencimiento 72 h), depósitos sin reclamar, devolución excepcional; páginas Mi saldo, Depósitos, Participantes y Ajustes del fondo (migración `00abfeaac3b4`).
- **2026-10-23** — Sección **Riesgos y problemas conocidos** (18 riesgos con impacto, mitigación y qué falta) y lista **Antes de recibir dinero real de terceros**.
- **2026-10-23** — **F6: resumen y cierre**: resumen del fondo con conciliación y ganancias por propietario o socio, mis ganancias y extracto CSV, comprobante del pago en la BD, avisos por campana / correo / Telegram y retiro de M10 (migración `ff5577d3faef`). Módulo completo.
- **2026-10-23** — **F5: salidas, comisión y retiros**: salidas en cola aplicadas en la liquidación (FIFO + permanencia, lo demás se queda), comisión escalonada marginal versionada, reparto versionado entre super admin y socios (residuo al de menor id), medios de pago cifrados con 48 h de espera, retiros pagados por fuera (COP, tasa, referencia); páginas Retiros y Comisiones y Mi saldo con Retirar / Sacar dinero (migración `a159e69da372`).
- **2026-10-23** — **F4: agentes del fondo**: pools por agente con NAV y unidades, cola de asignaciones, liquidación con vista previa (agente pausado y sin posiciones, equity por flujo de caja, lotes, UPDATE condicional), `FundCapitalPort` para el 1 % y el drawdown (agente de la billetera sin pool = sin capital); páginas Agentes del fondo y Mis agentes (migración `521b4d0aac1b`).
- **2026-10-26** — **Funding de perpetuos** en el flujo de caja del agente (`agent_pools.last_funding_id`, `agent_settlements.funding_total`, fila "De eso, funding de futuros" en la vista previa); la billetera suma Futuros ([M4](M04-ACCOUNTS-PORTFOLIO.md)). Migración `b7d4e2a91c63` ([M8](M08-ORDERS-EXECUTION.md)).
- **2026-10-26** — **Retiros entre billeteras** (decisión legal: sin bancos): direcciones cripto como medio de pago (red de las de depósito, validación por forma, memo), mínimo y comisión de red de Binance al pedir, `POST /withdrawals/{id}/lookup` y pago con txid comprobado contra el historial de retiros de Binance (completado, misma dirección y red; si no aparece, con nota), comisión de red a cargo de la persona, aviso con recibido, comisión, red, dirección, txid y explorador; `normalize_txid` acepta `Internal transfer N`. Migración `3e1b7c9d2a54`.
- **2026-10-23** — Fix: Comisiones y Mi saldo se caían si aún no había tabla de comisión (`data: []` tomado como tabla); `getFeeSchedule` normaliza `[]` a `null`.
- **2026-10-26** — **Billetera única de Binance y agentes demo:** `WalletContextResolver` asegura la billetera ([M4](M04-ACCOUNTS-PORTFOLIO.md)) antes de resolverla y el gateway ya no recibe `CredentialsCipher` (las credenciales están en el `.env`). Solo los agentes reales pueden abrirse al fondo; los demo ([M7](M07-BOTS-SIGNALS.md)) operan dinero simulado. Las ramas de billetera de práctica quedan sin uso (ver Posibles mejoras).
- **2026-11-26** — Avisos del fondo: el correo y Telegram respetan los interruptores de Notificaciones ([M12](M12-NOTIFICATIONS.md)); el token sale de la BD.
- **2026-12-01** — **Fondo dentro del agente:** pestaña **Fondo** en el detalle de cada agente real (abrir al fondo, asignar dinero, en cola, salidas, liquidar) (`PoolPanel`); `GET /api/fund/agents/by-bot/{bot_id}`. Se retira **Agentes del fondo** del menú: Resumen del fondo enlaza cada agente a su pestaña Fondo (`/#/agents/:id?tab=fund`) y las URLs viejas redirigen a `/#/admin/fund`; se borran `GET /api/fund/agents` y `GET /api/fund/agents/eligible`. Se quita el modo testnet del fondo (`WalletContext.sandbox`, `LIVE_USE_SANDBOX`): los agentes sandbox de [M7](M07-BOTS-SIGNALS.md) operan la testnet con monto propio y no entran al fondo.
- **2026-12-09** — **Cortos de perpetuos en el capital del agente** ([M8](M08-ORDERS-EXECUTION.md)): `AgentCapitalService.open_cost` lleva signo (`qty != 0`; un corto es deuda y resta lo que la venta sumó al flujo, así abrirlo no infla el capital ni el 1 %); `SettleAgentService` bloquea la liquidación con cualquier posición abierta (`open_cost != 0`, antes `> 0`). Sin tests en `tests/fund/`.
