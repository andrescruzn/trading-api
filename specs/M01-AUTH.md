# Módulo 1 — Auth & Frontend ✅ COMPLETO

← [Índice de módulos](_ROOT.md)

## Ficha

| Campo | Valor |
|---|---|
| Estado | ✅ Completo |
| Avance (alcance original) | 100 % — 7/7 entregables (+ 2 de 2026-10-19: endurecimiento de seguridad y vínculo de Telegram; + 4 de 2026-10-20: perfil propio, aviso de sesión abierta, bloquear/desactivar usuarios y auditoría visible; + 1 de 2026-10-22: roles del fondo común) |
| Madurez (estimada) | 84 % — ver [Avance](#avance) |
| Tablas | `users` (R/W), `roles` (R), `http_audit_<año>` (R; las escribe `AuditMiddleware`) |
| Depende de | — (es la base) |
| Lo usan | Todos los módulos (guardas `jwt_guard` / `role_guard`: `super_admin_required`, `staff_required`, `read_scope` / `write_scope`); el shell del frontend (`app-shell`) aloja todas las páginas; [M9](M09-ALERTS.md) usa el chat de Telegram vinculado |
| Prefijo API | `/api/users` (incluye `/api/users/me/telegram`) |
| Frontend | `frontend/src/modules/auth`, `app-shell`, `dashboard` |
| Última revisión | 2026-12-09 |

## Descripción

**En palabras simples:** Es la puerta de entrada al sistema. Se encarga de saber quién eres y si tienes permiso de entrar.

**Qué hace:**
- Te deja iniciar sesión **solo con un código de un solo uso (OTP)** que llega a tu correo: no hay contraseñas
- Guarda una "sesión" segura en tu navegador para que no tengas que pedir un código cada vez
- Limita cuántos códigos puedes pedir y probar por correo (sin bloquear tu cuenta); tras 5 intentos fallidos el código vigente deja de servir
- Te deja **conectar tu chat de Telegram** para aprobar desde el celular las señales de tus agentes ([M9](M09-ALERTS.md))
- Tiene tres roles (fondo común, 2026-10-22): **Super admin** (los propietarios: hacen todo), **Socio** (ve todo lo que ve un super admin, sin cambiar nada) e **Inversor** (solo lo suyo)

- Además es dueño del **frontend** (`frontend/`): el armazón de la app (menú lateral, migas de pan, menú de usuario), el inicio de sesión y el panel principal. Cada módulo de negocio pone sus páginas dentro de ese armazón.

**Por qué importa:** sin sesión válida no se puede usar ningún otro módulo, y el rol (`role_code` en la UI, `role_id` en la API) decide qué páginas y endpoints ve cada persona.

## Páginas

Hash routing: la URL real es `/#/<ruta>`.

**Públicas:**
- `/#/login` — Inicio de sesión con código por correo: se escribe el correo, llega un OTP de 6 dígitos (cuenta regresiva y botón para reenviar). `/` redirige a `/dashboard` o `/login` según haya sesión.

**Usuario (y demás roles):**
- `/#/dashboard` — **Inicio = resumen de la app** (desde 2026-12-09; ya no lista agentes): bienvenida con saludo según la hora, fecha y cuántos agentes analizan ahora; tarjeta **Señales por aprobar** (solo si hay alguna); **Tus agentes** con una tarjeta por tipo (Real, y para el staff también Sandbox y Demo) que lleva a su lista; la **billetera de Binance** en el tiempo (staff) o **Mi inversión en los agentes** (inversor); **Mejores estrategias** del track record y **Las reglas que nunca se saltan**. Cada tipo de agente tiene su página ([M7](M07-BOTS-SIGNALS.md)): `/#/live-agents`, `/#/sandbox-agents`, `/#/demo-agents`
- Menú de usuario (`nav-user`) → **Conectar Telegram** / **Telegram conectado**: diálogo para generar el enlace de vinculación (un solo uso, 10 min), confirmar con "Ya lo vinculé" o desvincular

**Admin:**
- `/#/admin/users` — "Usuarios" (Administración → Configuración): lista de usuarios con rol, estado y último ingreso, filtro por rol y, **solo para super admin**, "Invitar usuario" y menú de acciones por fila: **Cambiar rol** (Socio / Inversor, con aviso de lo que gana o pierde la persona) y **Bloquear / Desactivar / Activar cuenta** con confirmación. En la fila propia dice "Tú" y las filas de super admin no tienen menú (no se tocan desde la app). El socio ve la lista sin acciones.
- `/#/admin/audit` — "Auditoría" (Administración → Configuración): registro de los **cambios** hechos por la API y de **toda petición que falló** (quién, cuándo, qué ruta, resultado y duración; desde 2026-10-27 las consultas exitosas no se guardan), paginado en el servidor, con filtros por persona, tipo de evento, cambios / consultas con error, solo errores, texto en la ruta y rango de fechas; al hacer clic en una fila se abre el detalle (IP, navegador, mensaje que vio la persona).

**Socio e inversor:** no tienen páginas propias en este módulo. El shell muestra "Administración" a super admin y socio (al socio sin Telegram y sin botones de escritura en ninguna página), "Agentes demo" a super admin y socio (desde el 2026-10-26; "Mis cuentas" se retiró) y "Mi inversión" a `investor`.

## Entregables

Entregables:
- Login por OTP (email) — único método desde el 2026-10-08
- Dashboard con info del usuario y rol
- ~~Cambiar contraseña~~ (eliminado el 2026-10-08: no hay contraseñas)
- Logout con cookie HTTP-only
- `GET /api/users/me` (perfil del usuario autenticado)
- `GET /api/users` (solo admin): id, nombre, correo, rol, estado y último ingreso de cada usuario, para la columna Dueño de las vistas de Administración y la página Usuarios (2026-10-20)
- `PUT /api/users/{id}/role` (solo admin): cambiar el rol de otro usuario (2026-10-20)
- ✅ (2026-10-20) **Perfil propio:** `PUT /api/users/me` (`UpdateProfileService`, solo `full_name`) + diálogo **Mi perfil** en el menú de usuario (correo y rol de solo lectura)
- ✅ (2026-10-20) **Una sesión y avisar:** el 401 `AUTH_SESSION_REVOKED` explica que se entró desde otro dispositivo y el diálogo de sesión muestra ese `msg`; el correo del código avisa si ya hay una sesión abierta (`has_open_session`); el front relee `/users/me` cada 5 min y al volver a la pestaña (cambios de rol o nombre sin recargar)
- Security headers middleware (CSP, X-Frame-Options, etc.)
- 42 tests unitarios pasando
- ✅ (2026-10-08) Frontend React: shell con sidebar, login por código, dashboard y aviso de sesión expirada
- ✅ (2026-10-19) **Endurecimiento de seguridad**: `APP_ENV` por defecto `production`, `DEV_RETURN_OTP`, `OTP_HMAC_SECRET`, intentos fallidos del OTP persistentes, `TRUST_PROXY_HEADERS`, `OriginGuardMiddleware` (CSRF), `/docs` solo en desarrollo, `/health` sin detalles, `X-Request-ID` validado, redacción recursiva en la auditoría + script de purga, `CredentialsCipher` con rotación de claves, helpers `owner_scope` / `is_admin`
- ✅ (2026-10-19) **Vínculo de Telegram**: `POST /api/users/me/telegram/link`, `DELETE /api/users/me/telegram`, `telegram_linked` en `GET /api/users/me`, diálogo en el menú de usuario

Tablas usadas: `users`, `roles`
- ✅ (2026-10-20) **Bloquear / desactivar usuarios:** `PUT /api/users/{id}/status` (`UpdateUserStatusService`) + menú de acciones en Usuarios con confirmación; al bloquear o desactivar se cierra la sesión al instante
- ✅ (2026-10-20) **Auditoría visible:** `GET /api/audit-logs` (admin, paginado en el servidor, lee `http_audit_<año>`) + página Auditoría
- ✅ (2026-10-22) **Roles del fondo común:** `super_admin` (antes `admin`, mismo ID), `partner` (socio, solo lectura, ID 4) e `investor`; el rol `user` queda inactivo y sus usuarios pasan a inversor (migración `87dc7203af68` `m01_roles_fondo`). Guardas `super_admin_required` / `staff_required` y `read_scope` / `write_scope` (reemplazan `admin_required`, `is_admin`, `owner_scope`); el socio se bloquea en el guard JWT (`read_only_policy.py`); toda escritura de trading y configuración exige super admin; solo se invita o asigna socio o inversor; un super admin no se toca desde la app. Front: `useCanManage()` oculta toda acción de escritura
- ✅ (2026-10-20) **Registro solo por invitación:** `POST /api/users` (admin) crea la cuenta activa (correo, nombre, rol) y envía el correo de bienvenida (`WELCOME_TEMPLATE`, ahora con el enlace de entrada); "Invitar usuario" en Configuración → Usuarios

## Decisiones de diseño

| Decisión | Motivo | Alternativa descartada |
|---|---|---|
| **Login solo por OTP** al correo; sin contraseñas ni cambio/reset de contraseña. Se elimina la columna `users.password_hash` | Una sola vía de acceso, sin credenciales que robar ni reutilizar; no se guarda nada que no se use | Contraseña + OTP opcional (dos superficies de ataque) · dejar la columna nullable y vacía |
| JWT HS256 en cookie **HTTP-only** (`SameSite=Lax`, `Secure` en producción) | El JS de la página no puede leer el token → mitiga robo por XSS | Token en `localStorage` / header manual |
| Rotación de `token_current_jti` en cada sesión activa | Una sola sesión válida por usuario; iniciar sesión en otro sitio invalida la anterior | Tokens sin estado revocable solo por expiración |
| `role_id` va dentro del `subject` del JWT | Lo usaban las antiguas páginas Jinja para decidir sin consultar la BD (ver gotcha); hoy `jwt_guard` lee el rol de la BD | Consultar `users` en cada página |
| Páginas admin del front redirigen a `/dashboard` (`RoleGuard` en `_app/admin.tsx` / `_app/investor.tsx`); la API responde 403 | UX: el usuario sin permiso no ve un error crudo. El guard es solo UX: el backend valida el rol en cada endpoint | 403 con página de error |
| OTP se genera con `otp_generator` y se guarda **hasheado** (`otp_hasher`) | Si se filtra la BD, los códigos no son utilizables | OTP en claro con expiración corta |
| **Anti-enumeración en el login:** `POST /users/login` responde igual (200 `otp_required`) si el correo no tiene cuenta o está inactiva, sin generar OTP ni enviar correo; en `verify`, correo sin cuenta / sin código / vencido / incorrecto → 401 con el mismo texto (`OTP_VERIFY_ERROR_MESSAGES`), y `USER_NOT_ALLOWED` solo tras un código correcto. El front dice "Si {correo} tiene una cuenta, te enviamos un código" | La pantalla no confirma qué correos están registrados | Mensaje "No encontramos una cuenta con ese correo" (eliminado el 2026-10-08) |
| **Cambio de rol solo por un super admin y nunca sobre sí mismo** (`PUT /api/users/{id}/role`, código → ID con `AUTH_*_ROLE_ID`; desde 2026-10-22 solo `partner` / `investor`). Aplica desde la siguiente petición: el guard JWT lee el rol de la BD en cada request, así que no hace falta cerrar la sesión de la persona | Sin auto-cambio el sistema nunca se queda sin admin y nadie se quita el acceso por error | Regla de "último admin" (redundante si nadie puede cambiar su propio rol); revocar la sesión al cambiar el rol |
| **Sin lockout de cuenta; rate limit por correo e IP.** Por correo: 3 códigos pedidos y 5 intentos de verificación cada 10 min (`otp_request_rate_limiter` / `otp_verify_rate_limiter`); por IP: 10/min por ruta. Cuenta igual exista o no el correo. Pedir otro código reemplaza al anterior. Se eliminan `users.failed_attempts` y `users.login_locked_until` (migración `9ca3ab02fd7a`) | Con 6 dígitos y 10 min de vigencia, 5 intentos por ventana dejan ~1 en 200.000 de acertar; el lockout delataba qué correos tienen cuenta y dejaba bloquear cuentas ajenas | Lockout 3 fallos → 1 h (eliminado el 2026-10-08) |
| **Correo del OTP en segundo plano** (`MailerService.send_by_template_in_background` → `app/common/utils/background.py`, pool de 4 hilos, 3 intentos con esperas de 2 s y 10 s; el fallo final va al log con el correo enmascarado) | La respuesta no espera al SMTP: tarda lo mismo exista o no la cuenta y ya no hay 502 por el proveedor de correo | Envío síncrono con 502 `OTP_EMAIL_SEND_FAILED` (eliminado) · cola externa (Celery/Redis) |
| API **headless** bajo `/api` + SPA React separada (`frontend/`, hash routing) | Un solo contrato JSON para cualquier cliente; el front se despliega aparte y las URLs (`/#/bots`) no chocan con la API | Páginas Jinja2 servidas por FastAPI (eliminadas el 2026-10-08) |
| CSP única y restrictiva (`default-src 'none'`) para toda la API; excepción solo para `/docs` y `/redoc` | La API no sirve HTML propio | CSP por ruta con prefijos web |
| Sin refresh token: un 401 fuera del login cierra la sesión en el front, muestra "Tu sesión expiró" y vuelve a `/login` | Cookie HttpOnly con un solo `jti` activo; mantenerlo simple | Refresh token + rotación silenciosa |
| Roles en el front por `role_code` (`ROLES.SUPER_ADMIN/PARTNER/INVESTOR`, grupos `STAFF_ROLES` / `MANAGER_ROLES`) de `GET /api/users/me` | Independiente de los IDs de cada BD | Decidir por `role_id` o `role_label` |
| **Fondo común: super admin, socio e inversor** (2026-10-22). El rol `admin` se renombra a `super_admin` con el mismo ID; `user` se desactiva (no se borra) y sus usuarios pasan a `investor` | Los dueños operan una sola billetera para todos; el rol "Usuario" que opera su propio dinero ya no existe. Renombrar en vez de crear evita reasignar a los dueños y mantiene el ID en los `.env` | Mantener `admin` y añadir `super_admin` aparte (dos roles con el mismo poder) · borrar el rol `user` (rompe el FK de usuarios viejos) |
| **Socio = solo lectura en el guard JWT** (`read_only_policy.py`): con rol `partner`, todo POST/PUT/PATCH/DELETE da 403 `AUTH_READ_ONLY_ROLE` salvo una lista explícita (logout, rotate, `PUT /users/me`, Telegram propio, campana, backtests, seguir señales) | Defensa en profundidad sin otra consulta a la BD (el guard ya lee el rol); una ruta de escritura nueva queda bloqueada para el socio por defecto | Middleware aparte (otra lectura de token y BD) · confiar solo en `super_admin_required` en cada ruta |
| **`read_scope` / `write_scope`** en vez de `owner_scope`: lectura sin filtro de dueño para el staff (super admin + socio), escritura sin filtro solo para super admin | Separa ver de cambiar en un solo sitio para todos los módulos | Pasar flags `is_admin` sueltos en cada ruta |
| **Super admin no se invita ni se asigna desde la app**, y su rol y su estado no se cambian por API (`USER_SUPER_ADMIN_PROTECTED`, 422). Solo existe por el seed `users` | Los propietarios son fijos: nadie toma el control desde otra cuenta ni deja la plataforma sin dueños | Regla de "último super admin" |
| Auditoría HTTP con `AuditMiddleware` y tablas por año (`http_audit_<año>`) | Trazabilidad de los requests sin tocar el esquema principal; insert no bloqueante (inferido del código) | Solo logs de aplicación |
| **Auditoría HTTP solo de cambios y errores** (2026-10-27): no se guardan GET/HEAD/OPTIONS con status < 400, y la respuesta se resume a `{msg, errorCode}` (el envelope completo solo en errores ≤ 10 KB). Retención con `purge_http_audit.py` | El polling del front (señales cada 30 s; billetera, fondo y notificaciones cada 60 s) metía miles de filas al día por pestaña, con el `data` completo, sin valor de auditoría. Lo que importa del negocio ya queda en tablas propias (`signals`, `orders`, `ledger_entries`, depósitos y retiros con `resolved_by_user_id`, historial de agentes en `audit_logs`) | Quitar la página Auditoría · eliminar la auditoría HTTP del todo · seguir guardando todo |
| **Intentos fallidos del OTP en BD** (`users.otp_failed_attempts`): al llegar a `OTP_MAX_FAILED_ATTEMPTS` (5) se borra el código vigente (`OTP_TOO_MANY_ATTEMPTS`, mismo texto que un código inválido); se pone a 0 al pedir código nuevo o al acertar | El rate limit en memoria no se comparte entre workers; la cuenta no se bloquea (solo el código) y el mensaje no delata nada | Volver al lockout de cuenta |
| `APP_ENV` por defecto **`production`** | Si se olvida en un servidor, la app exige secretos reales (fail fast) en vez de arrancar con los de desarrollo | Default `development` (antes) |
| `DEV_RETURN_OTP` (solo tiene efecto con `APP_ENV=development`) decide si el login devuelve `otp_code` | Probar sin correo en local y poder apagarlo | Depender solo de `APP_ENV` |
| `OTP_HMAC_SECRET` propio para los códigos (vacío → `JWT_SECRET_KEY`) | Filtrar un secreto no compromete el otro | Reutilizar siempre `JWT_SECRET_KEY` |
| La IP real detrás de un proxy la resuelve **uvicorn** (`FORWARDED_ALLOW_IPS`); `client_ip()` en `rate_limiter.py` (compartido con la auditoría) solo usa `request.client.host` | uvicorn recorre `X-Forwarded-For` desde la derecha y solo confía en los proxies listados: el cliente no puede falsear su IP | `TRUST_PROXY_HEADERS` + primera IP de la cabecera (hasta 2026-12-16: falseable, saltaba el rate limit del OTP) |
| **`OriginGuardMiddleware`:** POST/PUT/PATCH/DELETE con `Origin` que no está en `CORS_ORIGINS` → 403 con envelope; sin `Origin` (curl, Telegram, servidores) pasa | Defensa CSRF además de `SameSite`; con `SameSite=None` es la defensa principal | Token CSRF en cada formulario |
| `/docs`, `/redoc` y `/openapi.json` solo con `APP_ENV=development` | En producción expondrían el mapa completo de la API sin sesión | Docs siempre activos |
| `/health` sin `environment` ni el texto del error de BD (va al log) | La ruta es pública | Devolver el detalle |
| `X-Request-ID` del cliente solo si cumple `[A-Za-z0-9._-]{1,64}`; si no, se genera uno | Evita inyectar saltos de línea o textos largos en los logs | Aceptar cualquier valor |
| `X-XSS-Protection: 0` | El filtro XSS de navegadores viejos se podía abusar; la protección real es la CSP (recomendación OWASP) | `1; mode=block` (antes) |
| Auditoría: **redacción recursiva** (dicts y listas, hasta 20 niveles, sin distinguir mayúsculas) de `password`, `otp_code`, `token`, `api_key`, `api_secret`, `secret`, `passphrase`, `private_key`, `enc_creds`, `webhook`, `webhook_url`, `authorization`, `link_url`… + script `database/scripts/redact_audit_payloads.py` para las filas viejas | Hasta 2026-10 las credenciales de exchange y las URLs de webhook podían quedar en claro en `http_audit_*` | Redactar solo en la raíz y en `data` |
| `CredentialsCipher` con **MultiFernet**: cifra con `CREDENTIALS_SECRET_KEY` y descifra también con `CREDENTIALS_PREVIOUS_KEYS`; `rotate(token)` re-cifra; sin clave fuera de development/testing → `RuntimeError` (en `Settings` y en el cipher) | Rotar la clave sin perder las credenciales guardadas; nunca arrancar con la clave de ejemplo en producción | Una sola clave (cambiarla invalidaba todo) |
| `read_scope(identity)` / `write_scope(identity)` (antes `owner_scope`) e `is_super_admin` / `is_staff` / `is_partner` / `is_investor` en `app/common/security/jwt/role_guard.py` | Una sola regla de propiedad (`user_id` o `None`) para todos los módulos | Copiarla en cada router |
| Vínculo de Telegram por código de un solo uso (`secrets.token_urlsafe(24)`, 10 min) guardado como **SHA-256** en `users.telegram_link_hash`; `telegram_chat_id` UNIQUE (si el chat ya era de otro usuario, se le quita) | El código no queda en claro; un chat pertenece a una sola cuenta | Guardar el código en claro o pedir el `chat_id` a mano |
| **Estado de la cuenta por un admin** (`PUT /api/users/{id}/status`): `active` · `blocked` (suspensión temporal, p. ej. actividad sospechosa) · `disabled` (la cuenta ya no se usa); los dos últimos impiden entrar por igual. Nunca sobre la propia cuenta (422); sin cambio no se escribe. Al bloquear/desactivar se pone `token_current_jti = NULL` y se borra el OTP pendiente | Efecto inmediato aunque el guard ya rechace cuentas inactivas; la diferencia blocked/disabled es solo de significado para quien administra | Borrar la cuenta (perdería el historial de órdenes y comisiones) |
| **Cuenta inactiva → 401 en el guard** (`AUTH_USER_NOT_ALLOWED`, antes 403 y sin texto en `AUTH_ERROR_MESSAGES`: la UI veía el código crudo) | El front solo cierra la sesión con un 401: con 403 la persona bloqueada seguía dentro del shell viendo errores; ahora vuelve a `/login` con "Tu cuenta no está activa…" | Distinguir en el front un 403 de rol de uno de cuenta (el envelope no trae el código) |
| **Bloquear o desactivar pausa los agentes** de la persona (decisión del usuario, 2026-10-20) | Sin la pausa, el scheduler (que no mira `users.status`) seguiría abriendo órdenes en modo Automático, también en live, con nadie supervisando. `UpdateUserStatusService` pasa sus agentes `running` a `paused` en el mismo commit; `paused` sigue bajando velas, así el SL/TP de las posiciones abiertas sigue vigilado. Al reactivar no se reanudan solos | Dejarlos corriendo y que el admin los detenga a mano; detenerlos (`stopped`), que deja el TP vigilado sin velas frescas |
| **Auditoría visible en M1** (`GET /api/audit-logs`): contrato `AuditEventRepository` en `users/domain`, lectura Core de `http_audit_<año>` (UNION ALL si el rango abarca varios años) en `users/infrastructure`. Solo devuelve método, ruta, status, duración, IP, user agent, el `msg` de la respuesta y, en pedir/verificar código, el correo con el que se intentó entrar | La auditoría ya es parte de la seguridad de M1 y la página vive junto a Usuarios. Los payloads completos no salen (datos personales, respuestas enteras); los secretos ya vienen redactados | Leer `audit_logs` (nadie la escribe) · módulo nuevo `audit` · devolver los payloads |
| **Alta solo por invitación del admin** (`InviteUserService`): la cuenta nace activa y la persona entra con el OTP de siempre; el correo de bienvenida sale en segundo plano | El login ya es por código: no hace falta token de invitación ni contraseña; si el correo falla, la persona igual puede pedir su código | Enlace de invitación con token que caduca (tabla nueva) · registro abierto |

## Avance

| Métrica | Valor | Evidencia |
|---|---|---|
| Alcance original | **100 %** (7/7) | Todos los entregables del roadmap están implementados |
| Madurez | **≈ 84 %** | Funcionalidad 100 · Tests 60 · Seguridad 95 · Operación 80 |

- **Tests (60):** hay tests de `get_me`, security headers / API headless y 3 suites de auditoría; **no hay** tests de `login_otp` ni `verify_otp` (el único camino de login, ahora con contador de intentos), `logout`, `rotate_token`, `OriginGuardMiddleware`, la redacción recursiva, `CredentialsCipher` con rotación, `TelegramLinkService`, ni tests del frontend.
- **Seguridad (95):** OTP hasheado con secreto propio, de un solo uso e invalidado tras 5 fallos; rate limit por correo e IP (IP real solo detrás de proxy de confianza); anti-enumeración; cookies seguras; defensa CSRF por `Origin`; docs ocultos en producción; auditoría sin secretos; fail fast sin claves en producción.
- **Operación (80):** rotación de la clave de credenciales sin downtime y script de purga de la auditoría; gestión de usuarios desde la UI (invitar, rol y estado) y auditoría visible para el admin (2026-10-20); si el correo (SMTP) falla, nadie puede entrar.

## Posibles mejoras

| Prioridad | Mejora | Esfuerzo |
|---|---|---|
| Alta | Tests para `login_otp` y `verify_otp` (único camino de login, con `otp_failed_attempts`), `logout`, `rotate_token`, `OriginGuardMiddleware` y la redacción recursiva de la auditoría | S |
| Media | Extender el rate limit a `/api/candles/fetch` y `/api/orders` (desde 2026-10-19 ya cubre auth, las dos rutas de la IA y "Actualizar datos" del agente, por usuario) | S |
| Media | Script para re-cifrar todas las credenciales con la clave nueva (`CredentialsCipher.rotate`) y poder retirar `CREDENTIALS_PREVIOUS_KEYS` | S |
| Media | Tests del frontend (al menos login, api-client y guards de rol) | M |
| Media | 2FA/TOTP opcional para admin e inversores (manejan dinero) | M |
| Media | CRUD de usuarios (no hay endpoint de alta; hoy solo el seed `users`) | M |
| Media | Permitir varias sesiones (varios dispositivos) con un JTI por sesión | M |
| Media | Rate limit en Redis: hoy es en memoria (se reinicia con el proceso y no se comparte entre instancias) | S |
| Baja | Cola de correo persistente: hoy un reinicio pierde los correos aún no enviados | M |

## Fuera de alcance y pendientes conocidos

- Alta de usuarios desde la UI (no hay endpoint de registro en el módulo).
- SSO / OAuth.
- Sesiones concurrentes (hoy una sola por usuario).
- Contraseñas (login, cambio o recuperación): se eliminaron por decisión de diseño.

## Detalle técnico

### Tablas en BD
| Tabla | Uso |
|-------|-----|
| `users` | Usuarios, OTP, JTI de sesión, last_login_at (sin columnas de contraseña ni de lockout). Desde 2026-10-19: `otp_failed_attempts INT NOT NULL DEFAULT 0` (migración `218d50385270`), `telegram_chat_id BIGINT NULL` + `uq_users_telegram_chat`, `telegram_link_hash VARCHAR(64) NULL` + `idx_users_telegram_link`, `telegram_link_expires_at TIMESTAMP(6) NULL` (migración `f51e2dad9c13`). Desde 2026-10-20: `notifications_seen_at TIMESTAMP(6) NULL` (última vez que abrió la campana; `NULL` = todas sin leer; la escribe [M9](M09-ALERTS.md) con `UserRepository.set_notifications_seen_at`; migración `45ba83355691`) |
| `roles` | id=1→user, id=2→admin |

### Modelos ORM
- `app/modules/users/infrastructure/user_model.py` → `UserModel` (tabla `users`)
- `app/modules/users/infrastructure/role_model.py` → `RoleModel` (tabla `roles`)

### Repositorios
- `app/modules/users/domain/user_repository.py` — interfaz ABC
- `app/modules/users/infrastructure/user_repository_impl.py` — `SqlAlchemyUserRepository`

### Servicios (`app/modules/users/services/auth/`)
| Archivo | Función |
|---------|---------|
| `login_otp_service.py` | Solicitar OTP por email |
| `verify_otp_service.py` | Verificar OTP y emitir cookie |
| `logout_service.py` | Revocar cookie y limpiar JTI |
| `rotate_token_service.py` | Rotar JTI en sesión activa |
| `get_me_service.py` | Perfil del usuario autenticado (incluye `telegram_linked` y, desde 2026-11-26, `telegram_available` y `email_notifications`: canales activos en [M12](M12-NOTIFICATIONS.md)) |

`app/modules/users/services/telegram/telegram_link_service.py` → `TelegramLinkService`: `create_link(user_id)` (`TELEGRAM_NOT_CONFIGURED` 503 si Telegram no está activo o sin @usuario del bot en [M12](M12-NOTIFICATIONS.md); devuelve `https://t.me/<bot>?start=<código>` y `expires_at`), `confirm(code, chat_id)` (lo llama el bot de Telegram, [M9](M09-ALERTS.md)), `unlink(user_id)`. Factory: `AuthServiceFactory.telegram_link()`. Repo: `get_by_telegram_chat_id`, `get_by_telegram_link_hash`.

### Endpoints (`/api/users/...`)
Todas las rutas REST se montan bajo `settings.API_PREFIX` (`/api`) en `app/app_factory.py`; el router declara `prefix="/users"`. `/health` queda en la raíz.

| Método | Ruta | Auth |
|--------|------|------|
| POST | `/api/users/login` | — (`{email}` → envía OTP por correo) |
| POST | `/api/users/login/otp/verify` | — |
| POST | `/api/users/logout` | cookie |
| POST | `/api/users/token/rotate` | cookie |
| GET  | `/api/users/me` | cookie (incluye `telegram_linked`, `telegram_available`, `email_notifications`) |
| PUT  | `/api/users/me` | cookie (`{full_name}`; vacío o `null` lo borra; 404 `USER_NOT_FOUND`) |
| POST | `/api/users` | super admin (`{email, full_name?, role_code: partner\|investor}`; 409 `USER_EMAIL_TAKEN`, 422 `USER_INVALID_EMAIL` / `USER_INVALID_ROLE`) |
| GET  | `/api/users` | staff: super admin y socio (`id`, `email`, `full_name`, `role_code`, `role_label`, `status`, `last_login_at`; sin OTP, JTI ni Telegram) |
| PUT  | `/api/users/{id}/role` | super admin (`{role_code: partner\|investor}`; 422 `USER_CANNOT_CHANGE_OWN_ROLE` / `USER_INVALID_ROLE` / `USER_SUPER_ADMIN_PROTECTED`, 404 `USER_NOT_FOUND`) |
| PUT  | `/api/users/{id}/status` | super admin (`{status: active\|blocked\|disabled}`; 422 `USER_CANNOT_CHANGE_OWN_STATUS` / `USER_SUPER_ADMIN_PROTECTED` / `USER_INVALID_STATUS` (o 422 de Pydantic), 404 `USER_NOT_FOUND`; blocked/disabled revoca la sesión) |
| GET  | `/api/audit-logs` | staff (`page`, `page_size` ≤ 100, `user_id`, `event_type`, `date_from` incluida, `date_to` excluida (ISO; sin zona = UTC), `path` (texto en la ruta, ≤ 200), `kind` = `read`\|`write`, `only_errors`; `data: {items, pagination}`; 422 `AUDIT_INVALID_DATE_RANGE` / `AUDIT_INVALID_EVENT_TYPE` / `AUDIT_INVALID_KIND` / `AUDIT_INVALID_PATH`) |
| POST | `/api/users/me/telegram/link` | cookie (enlace de vinculación de un solo uso) |
| DELETE | `/api/users/me/telegram` | cookie (desvincula el chat) |

El router de Telegram (`app/modules/users/rest/telegram/routes.py`, `prefix="/users/me/telegram"`) se registra como `telegram_link_router`; textos en `rest/telegram/error_messages.py`. `GET /api/users` vive en `rest/users/routes.py` (`users_router`) → `ListUsersService` / `UpdateUserRoleService` / `UpdateUserStatusService` (`services/users/`) → `UserRepository.list_all()` / `update()`; textos en `rest/users/error_messages.py`. En el front: `auth/api/users.api.ts`, `useUsersQuery` / `useOwners` (`auth/hooks/use-users-queries.ts`) y `OwnerCell` (`auth/components/owner-cell.tsx`); página `auth/pages/admin-users.tsx` + `auth/components/user-role-dialog.tsx` + `auth/components/user-status-dialog.tsx` + `useUpdateUserRoleMutation` / `useUpdateUserStatusMutation` (`auth/hooks/use-users-mutations.ts`); `ROLE_LABELS` / `ROLE_OPTIONS` en `auth/lib/roles.ts`; `USER_STATUSES` / `USER_STATUS_LABELS` / `UserStatusChange` en `auth/lib/user-status.ts`.

**Auditoría (lectura):** `rest/audit/routes.py` (`audit_router`, `prefix="/audit-logs"`, textos en `rest/audit/error_messages.py`) → `AuditServiceFactory` (`providers/audit_provider.py`) → `ListAuditEventsService` (`services/audit/`) → `AuditEventRepository` (`domain/audit_event_repository.py`; entidad `AuditEvent` + `AuditEventFilters` en `domain/audit_event.py`) → `SqlAlchemyAuditEventRepository` (`infrastructure/audit_event_repository_impl.py`, **no** exportado en el barrel de `infrastructure` para no crear un ciclo con `jwt_guard`). Usa `get_existing_table(year, bind)` de `app/common/audit/audit_table_factory.py` (nunca crea tablas al leer) y `Page` / `PageRequest` de `app/common/contracts/pagination.py`. Sin `date_from` busca el año de `date_to` (o el actual) y el anterior.

### Errores
- Todo error (401/403/404/405/422/429) sale con el envelope `{msg, errorCode, data}` (`app/common/errors/errors.py`).
- Errores del guard (`AuthException`) → texto de UI en español de `AUTH_ERROR_MESSAGES` (`app/common/errors/error_messages.py`); 422 → `data: [{field, message}]`; 429 → `data.retry_after_seconds` + header `Retry-After`.
- Mensajes de las rutas de auth: `app/modules/users/rest/auth/error_messages.py` (`OTP_VERIFY_ERROR_MESSAGES`: un solo texto para código inválido, vencido o no solicitado).

### Frontend (`frontend/src/modules/...`)
| Ruta | Archivo de ruta | Página / componentes |
|-----|----------|----|
| `/#/login` | `routes/_auth/login.lazy.tsx` | `auth/pages/login.tsx` + `auth/components/login-form.tsx` (correo → código, `InputOTP`, `useCountdown`) |
| `/#/dashboard` | `routes/_app/dashboard.lazy.tsx` | `dashboard/pages/dashboard.tsx` + `dashboard/components/` (`dashboard-hero`, `agent-modes-section` + `agent-mode-card`, `wallet-trend-card`, `my-investment-card`, `top-strategies-card`, `trading-rules-strip`), `dashboard/hooks/use-agent-modes.ts`, `dashboard/lib/agent-modes.ts`; gráficos con `shared/components/area-trend-chart.tsx` y `sparkline.tsx` (SVG propio, sin librería) |
| `/#/admin/users` | `routes/_app/admin/users.lazy.tsx` | `auth/pages/admin-users.tsx` + `user-role-dialog.tsx` + `user-status-dialog.tsx` |
| `/#/admin/audit` | `routes/_app/admin/audit.lazy.tsx` | `auth/pages/admin-audit.tsx` + `auth/components/audit-event-sheet.tsx`; `auth/api/audit.api.ts`, `auth/hooks/use-audit-queries.ts` (`useAuditEventsQuery`, `keepPreviousData`), `auth/lib/audit-labels.ts`. Paginación propia con `TablePagination` (DataTable con `paginate={false}`); las fechas del filtro son días locales enviados como ISO con offset |

- **API:** `auth/api/auth.api.ts` (`requestOtp`, `verifyOtp`, `logout`, `me` con `telegram_linked`, y las llamadas de vincular/desvincular Telegram) y `auth/hooks/use-auth-mutations.ts`.
- **Telegram:** `app-shell/components/telegram-link-dialog.tsx` (`TelegramLinkDialog`: "Generar enlace" → "Abrir Telegram" → "Ya lo vinculé" refresca `GET /users/me`; "Desvincular"), abierto desde `nav-user.tsx` ("Conectar Telegram" / "Telegram conectado").
- **Sesión:** `auth/context/auth-provider.tsx` + `auth/hooks/use-auth.ts` (`{status, user, refreshUser, clear}`); `routes/__root.tsx` carga `GET /api/users/me` antes de renderizar. `_app.tsx` sin sesión → `/login`.
- **Roles:** `auth/lib/roles.ts` (`ROLES`, `STAFF_ROLES`, `MANAGER_ROLES`, `ASSIGNABLE_ROLE_OPTIONS` = Socio / Inversor), `auth/components/has-role.tsx`, `auth/hooks/use-has-role.ts`, `auth/hooks/use-can-manage.ts` (`useCanManage()`: oculta las acciones de escritura en agentes, señales, órdenes, mercado, estrategias, alertas, inversores y facturación), `auth/layouts/role-guard.tsx` (`AdminGuardLayout` = staff, `InvestorGuardLayout`, `ManagerGuard` en Crear agente y Mis cuentas).
- **Sesión expirada:** `shared/lib/api-client.ts` — un 401 fuera de `/users/login`, `/users/login/otp/verify`, `/users/logout` y `/users/me` llama `endSession(true, msg)` → `auth/lib/session-expired-store.ts` (zustand, guarda el `msg` del 401) → `auth/components/session-expired-dialog.tsx` en `/login` ("Tu sesión se cerró" + el motivo). No hay refresh token. `auth-provider.tsx` relee `/users/me` cada 5 min y al volver a la pestaña; un fallo ahí no cierra la sesión.
- **Perfil:** `app-shell/components/profile-dialog.tsx` (`ProfileDialog`) desde "Mi perfil" en `nav-user.tsx`; `updateProfile` en `auth.api.ts` y `useUpdateProfileMutation` (llama `refreshUser()`).
- **Shell:** `app-shell/layouts/app-shell.tsx` (sidebar + breadcrumb + campana `NotificationsBell` de [M9](M09-ALERTS.md)), `app-shell/components/app-sidebar.tsx` (`navSections`: General, Mercado, Trading, "Mi inversión" con `role: investor`, "Administración" con `role: admin`), `nav-user.tsx` (menú de usuario: datos, Telegram y cerrar sesión), `app-brand.tsx`, `app-not-found-page.tsx`; migas con `usePageBreadcrumb`.
- **Compartido:** `shared/lib/api-client.ts` (`credentials: 'include'`, desempaqueta `{msg, errorCode, data}`, lanza `ApiClientError` si `errorCode >= 400`), `DataTable`, `OptionSelect`, `StatCard`, `PageListHeader`, `ErrorAlert`, `shared/lib/format.ts`.
- **Variables de entorno:** `.env.frontend` en la raíz (copiar de `.env.frontend.example`, no se commitea): `VITE_API_URL` (URL completa; dev `http://localhost:8000/api`, sin proxy). `pnpm dev` → `http://localhost:5193`.
- Convenciones: skill [`frontend`](../.claude/skills/frontend/SKILL.md).

### Middleware relevante
- `app/common/security/security_headers.py` — CSP restrictiva (`default-src 'none'; frame-ancestors 'none'`) en toda la API; `_is_docs_route()` relaja la CSP solo para `/docs` y `/redoc` (Swagger UI / ReDoc desde `cdn.jsdelivr.net`). `X-XSS-Protection: 0`.
- `app/common/security/origin_guard.py` — `OriginGuardMiddleware` (registrado en `app_factory.py` dentro de CORS para que el 403 lleve cabeceras CORS): escrituras con `Origin` fuera de `CORS_ORIGINS` → 403 "No se permite esta acción desde ese sitio.".
- `app/common/logging/middleware.py` — `X-Request-ID` del cliente solo si cumple `[A-Za-z0-9._-]{1,64}`.
- `app/common/security/rate_limiter.py` — `client_ip(request)` (`request.client.host`; la IP tras el proxy la pone uvicorn con `FORWARDED_ALLOW_IPS`), `check_user_rate_limit(limiter, user_id)` y `agent_analysis_rate_limiter` ([M6](M06-AI-AGENT.md)).
- `app/common/security/jwt/role_guard.py` — `super_admin_required`, `staff_required`, `read_scope`, `write_scope`, `is_super_admin`, `is_staff`, `is_partner`, `is_investor` (exportados en `app.common.security.jwt`).
- `app/common/security/jwt/read_only_policy.py` — `is_read_only_violation(role_id, method, path)`: lista permitida de escrituras del socio; lo llama `token_required_actual` (403 `AUTH_READ_ONLY_ROLE`).
- `app/common/security/credentials_cipher.py` — `CredentialsCipher.from_settings()` (MultiFernet con `CREDENTIALS_SECRET_KEY` + `CREDENTIALS_PREVIOUS_KEYS`), `rotate(token)`; lo usan [M4](M04-ACCOUNTS-PORTFOLIO.md) y [M8](M08-ORDERS-EXECUTION.md).
- `app/modules/health/rest/routes.py` — `/health` sin `environment` ni detalle del error de BD.
- `app/app_factory.py` — `docs_url`, `redoc_url` y `openapi_url` solo con `APP_ENV=development`.
- `app/common/audit/` — AuditMiddleware, tablas `http_audit_<año>`; `_resolve_event_type` quita `API_PREFIX` antes de mapear (`/api/users/login` → `/users/login`).
- `settings.CORS_ORIGINS` (dev): `http://localhost:5193`, `http://127.0.0.1:5193` y `:5173`; el front llama directo a la API con CORS (sin proxy de Vite). `localhost:5193` → `localhost:8000` es same-site, así que la cookie `SameSite=Lax` viaja; no mezclar `localhost` con `127.0.0.1`.

### Roles en BD
- `role_id=1` → Usuario (`user`) — **inactivo** desde 2026-10-22 (sus usuarios pasaron a inversor)
- `role_id=2` → Super admin (`super_admin`, antes `admin`) — los propietarios; `settings.AUTH_SUPER_ADMIN_ROLE_ID` (acepta `AUTH_ADMIN_ROLE_ID` como respaldo)
- `role_id=4` → Socio (`partner`, solo lectura) — `settings.AUTH_PARTNER_ROLE_ID`
- `role_id=3` → Inversor (`investor`) — participante del fondo común ([M11](M11-FUND.md)): ve lo suyo en `/#/my-fund`; `settings.AUTH_INVESTOR_ROLE_ID = 3`
- No hardcodear IDs: usar `settings.AUTH_SUPER_ADMIN_ROLE_ID` / `settings.AUTH_PARTNER_ROLE_ID` / `settings.AUTH_INVESTOR_ROLE_ID`.

### Auditoría HTTP (`app/common/audit/`)
- `AuditMiddleware` (`BaseHTTPMiddleware`) guarda los **cambios** (POST/PUT/PATCH/DELETE) y **toda respuesta con status ≥ 400** (también las consultas fallidas). Las consultas exitosas (GET/HEAD/OPTIONS < 400) se devuelven sin leer el body ni insertar nada (desde 2026-10-27).
- Respuesta guardada (`summarize_response` en `audit_sanitizer.py`): en éxito solo `{msg, errorCode}`; en error el envelope redactado si pesa ≤ `MAX_BODY_BYTES` (10 KB) y, si pesa más, solo `{msg, errorCode}`. El request se guarda redactado si pesa ≤ 10 KB.
- Tablas dinámicas por año: `http_audit_2026`, `http_audit_2027`… se crean solas en el primer request del año.
- **No bloqueante:** el insert se hace en un hilo daemon, no afecta la latencia del usuario.
- `event_type`: `POST /users/login` → siempre `LOGIN_OTP_REQUEST`; además `VERIFY_OTP`, `LOGOUT`, `ROTATE_TOKEN`, `GET_PROFILE` (solo si `GET /users/me` falla) y el resto `HTTP_REQUEST`.
- **Se ve en la app** desde 2026-10-20: `GET /api/audit-logs` + página Auditoría (ver Endpoints). La tabla ORM `audit_logs` (`audit_log_model.py`) es otra cosa: desde 2026-10-27 guarda el historial de los agentes ([M7](M07-BOTS-SIGNALS.md)) y no se lee en esta página.
- Índices por tabla: `(ts)`, `(user_id, ts)`, `(event_type, ts)`: cubren el orden y los filtros por persona y tipo. El filtro por texto en la ruta (`LIKE '%x%'`), por consultas/cambios (`method`) y "solo errores" (`status_code`) no usan índice: recorren las filas del rango de fechas. Si la tabla crece mucho, valorar `(status_code, ts)` o `(method, ts)` (las tablas se crean en runtime: cambiar `audit_table_factory.py` y añadirlos a mano en las ya creadas).
- Campos redactados (`audit_sanitizer.py`, en cualquier nivel de dicts y listas, hasta 20 niveles, clave sin distinguir mayúsculas) → `"***REDACTED***"` (la clave se preserva). Request: `password`, `current_password`, `new_password`, `otp_code`, `token`, `access_token`, `api_key`, `apikey`, `api_secret`, `secret`, `passphrase`, `private_key`, `enc_creds`, `credentials_ref`, `webhook`, `webhook_url`, `authorization`. Response: `token`, `access_token`, `otp_code`, `enc_creds`, `credentials_ref`, `link_url`, `webhook`, `webhook_url`.
- Rutas excluidas: `/health`, `/docs`, `/redoc`, `/openapi.json`, `/favicon` y `/api/telegram/webhook` (lleva el código de vinculación).
- IP: `client_ip()` del rate limiter (la resuelve uvicorn con `FORWARDED_ALLOW_IPS`).
- **Filas viejas:** `database/scripts/redact_audit_payloads.py` re-aplica el sanitizador a las tablas `http_audit_<año>` (idempotente, lotes de 500): `uv run python -m database.scripts.redact_audit_payloads --dry-run` y luego sin `--dry-run`. Después, **rotar las API keys** que pudieron quedar expuestas. Lo ejecuta el usuario.
- **Retención:** `database/scripts/purge_http_audit.py` borra por lotes de 5.000 las filas con más de `--older-than-days` días (180 por defecto) y, con `--drop-reads`, las consultas exitosas guardadas antes de 2026-10-27. `--dry-run` solo cuenta. No elimina tablas vacías. Lo ejecuta el usuario: `uv run python -m database.scripts.purge_http_audit --drop-reads --dry-run`.
- Para columnas `TIMESTAMP(6)` en SQLAlchemy Core usar `sqlalchemy.dialects.mysql.TIMESTAMP(fsp=6)`.

### Dashboard — resumen de la app (`/#/dashboard`, desde 2026-12-09)
- **Bienvenida** (`DashboardHero`): "Buenos días/tardes/noches, {nombre}" según la hora de Colombia (`appHourNow`), fecha larga (`formatTodayLong`), último ingreso y píldora "N de M agentes analizan el mercado ahora" (punto que late si hay alguno). Botones **Ver agentes reales** y **Crear agente real** (solo `useCanManage`).
- **Señales por aprobar** (`PendingSignalsCard` de [M7](M07-BOTS-SIGNALS.md)), solo si hay alguna.
- **Tus agentes** (`useAgentModes`): una `AgentModeCard` por tipo con total, activos, barra apilada por estado (Analizando verde `chart-1`, En pausa ámbar `chart-3`, Detenidos gris, Con error rojo; siempre con leyenda y número) y el dinero (real: valor de la billetera para staff; sandbox: saldo de prueba; demo: dinero simulado). Toda la tarjeta lleva a su lista. El inversor solo ve la de reales: las queries de sandbox y demo van con `enabled: isStaff`.
- **Staff → Billetera de Binance** (`WalletTrendCard`): `total_value` de `GET /api/wallet/snapshots?limit=120` en un gráfico de área con tooltip y teclado, variación % del período y tres cifras de `GET /api/fund/overview` (En agentes, Disponible, Por asignar). **Inversor → Mi inversión en los agentes** (`MyInvestmentCard`, `GET /api/fund/me/summary`): valor, aportado, resultado y total ganado. El inversor nunca pide `/wallet` ni `/fund/overview` (le darían 403).
- **Mejores estrategias** (`TopStrategiesCard`, `GET /api/performance/strategies?mode=`): top 4 por retorno acumulado con sparkline de la curva; el staff cambia entre Real / Sandbox / Demo.
- **Las reglas que nunca se saltan**: régimen, 1 %, tamaño de posición y riesgo/beneficio 2:1.
- Sin endpoint nuevo: todo sale de endpoints existentes y comparte caché con las páginas de cada tipo.
- Sidebar: **General** (Inicio · Agentes reales · Agentes sandbox y Agentes demo para super admin y socio) · **Operar** (Alertas) · **Explorar** (Explorar mercados, Estrategias, Track record, Backtesting) · Mi inversión · Administración (Notificaciones, Fondo, Datos de mercado, Configuración).

## Gotchas críticos

### Gotcha crítico — JWT subject
El JWT debe incluir `role_id` para que las páginas admin funcionen:
```python
subject={"user_id": user.id, "role_id": user.role_id}
```
Servicios que crean tokens (los 2 deben tener `role_id`):
- `verify_otp_service.py`
- `rotate_token_service.py`

Histórico (UI Jinja, eliminada el 2026-10-08): sin `role_id` en el JWT, `_get_identity_from_cookie()` retornaba `role_id=0` y las páginas admin redirigían al dashboard. Hoy `jwt_guard` lee el rol de la BD y el front decide por `role_code` de `GET /api/users/me`; se mantiene `role_id` en el subject por compatibilidad.
- **NUNCA usar `curl` para hacer login durante el debugging**: cambia `token_current_jti` e invalida la sesión activa del navegador (el front verá un 401 y mostrará "Tu sesión expiró").

### Gotcha — roles del fondo común sin la migración
El backend compara roles por ID (`AUTH_SUPER_ADMIN_ROLE_ID` = 2) pero el front decide por `role_code`. Sin la migración `87dc7203af68` (`m01_roles_fondo`) el rol 2 sigue con `code = 'admin'`: la API deja hacer todo a los propietarios, pero el front no reconoce `admin` y les oculta la Administración y todos los botones de escritura. Solución: `uv run alembic upgrade head`. Además, `GET /users/me` se relee cada 5 min: tras migrar, recargar la página.

### Gotcha — escritura nueva y el socio
`token_required_actual` rechaza toda escritura de un socio que no esté en `read_only_policy.py`. Si una ruta nueva de escritura debe poder usarla el socio sobre sí mismo (p. ej. sus solicitudes del fondo), hay que añadir su patrón a la lista; si no, el socio recibe 403 "Como socio puedes revisar todo, pero no hacer cambios".

### Gotcha — rutas del front sin `/api`
En `frontend/src/modules/<x>/api/*.api.ts` las rutas se escriben **sin** `/api` (`api.get('/bots')`): el prefijo lo pone `VITE_API_URL`. Escribir `/api/bots` en el front genera `/api/api/bots` → 404 con envelope.

### Gotcha — `.env.frontend` vs `.env`
Vite **no** lee el `.env` del backend: `vite.config.ts` carga `.env.frontend` a mano. Solo las variables `VITE_*` llegan al navegador; nunca poner secretos ahí.

### Gotcha — `APP_ENV` vacío = producción
Desde 2026-10-19, sin `APP_ENV` la app arranca como `production`: exige `JWT_SECRET_KEY`, `CORS_ORIGINS` y `CREDENTIALS_SECRET_KEY` (si falta alguno, `RuntimeError` al arrancar), marca la cookie `Secure` y oculta `/docs`. En local hay que poner `APP_ENV=development` en el `.env`.

### Gotcha — 403 "No se permite esta acción desde ese sitio."
Lo devuelve `OriginGuardMiddleware` cuando una escritura llega con un `Origin` que no está en `CORS_ORIGINS` (p. ej. el front servido desde un host o puerto nuevo). Añadir el origen a `CORS_ORIGINS`.

### Gotcha — IP detrás de un proxy
Si todos los usuarios aparecen con la misma IP (la del proxy) en la auditoría y el rate limit, falta la IP del proxy en `FORWARDED_ALLOW_IPS` (vale para `python -m app.main` y para el CLI de uvicorn; por defecto `127.0.0.1`). La imagen Docker ya confía en las redes privadas (Traefik de Coolify). **Nunca `*`:** uvicorn tomaría la primera IP de la cabecera y el cliente podría falsearla. La app no vuelve a leer `X-Forwarded-For`.

### Settings nuevos (2026-10-19)
```
APP_ENV=development            # vacío → production
DEV_RETURN_OTP=true            # solo con development
TRUST_PROXY_HEADERS=false      # retirado el 2026-12-16 → FORWARDED_ALLOW_IPS (uvicorn)
OTP_HMAC_SECRET=               # vacío → JWT_SECRET_KEY
OTP_MAX_FAILED_ATTEMPTS=5
CREDENTIALS_PREVIOUS_KEYS=     # claves Fernet anteriores, separadas por comas (solo descifran)
```

## Tests

- `tests/users/test_update_user_status_service.py` (10: revoca sesión y OTP, no escribe si no cambia, propio estado, estado inválido, 404, rollback) y `tests/users/test_list_audit_events_service.py` (12: años consultados, fechas UTC/offset, rango inválido, validación de tipo de evento, tipo de acción y ruta, página acotada). La consulta SQL (`SqlAlchemyAuditEventRepository`) no tiene test contra MySQL.
- `tests/users/test_get_me_service.py` y 45 tests de auditoría en `tests/common/audit/` (incluye que `/users/login` se registra como `LOGIN_OTP_REQUEST` aunque llegue `password`). Los tests de `login_password` y `change_password` se eliminaron junto con esos servicios.
- `tests/common/security/test_security_headers.py`: CSP restrictiva en la API, CSP de `/docs`, `X-Frame-Options`, `nosniff`; API headless (raíz → 404 JSON, las páginas viejas ya no existen, endpoint protegido exige auth, 422 con envelope).
- `tests/web/` se eliminó junto con las páginas Jinja.
- **Huecos:** `login_otp`, `verify_otp` (único camino de login, con contador de intentos), `logout`, `rotate_token`, `OriginGuardMiddleware`, redacción recursiva y script de purga, `CredentialsCipher` con rotación, `TelegramLinkService`; sin tests del frontend. Los tests de auditoría existentes no se actualizaron para los campos nuevos (no se ejecutaron en esta revisión).

### Gotcha — anti-enumeración
- Pedir código y verificarlo responden igual exista o no la cuenta (mismo status, mismo `msg`, mismo límite por correo, correo en segundo plano).
- **Excepción en development:** `otp_code` solo viene en la respuesta si la cuenta existe y `DEV_RETURN_OTP=true` (por defecto `true`). Nunca sale con `APP_ENV` distinto de `development`.
- **Demasiados intentos:** tras `OTP_MAX_FAILED_ATTEMPTS` fallos el código se borra y la respuesta es la misma que con un código inválido (`OTP_TOO_MANY_ATTEMPTS` comparte texto); hay que pedir otro código.
- **Requiere la migración `218d50385270`** (`users.otp_failed_attempts`): sin ella `verify_otp` falla al leer o escribir el contador.
- El rate limit vive en memoria del proceso: con varias instancias de la API cada una cuenta por separado (ver mejoras).
- Si el SMTP falla tras los reintentos la persona no recibe nada y la UI no lo sabe: debe pedir otro código. Revisar el log `app.modules.mailer.services.mailer_service`.

## Riesgos

- Sesión única por usuario: un login accidental (p. ej. una prueba con `curl`) cierra la sesión del navegador.
- El correo es el único factor: si el SMTP falla nadie puede entrar, y quien controle el correo controla la cuenta.
- `JWT_SECRET_KEY` débil comprometería todas las sesiones; en desarrollo hay un valor por defecto (`dev-only-change-me`) y fuera de desarrollo `Settings` falla rápido si falta (también si falta `CREDENTIALS_SECRET_KEY`).
- Las filas de `http_audit_*` anteriores a 2026-10-19 pueden tener API keys de exchange en claro hasta que se ejecute `redact_audit_payloads.py` (y conviene rotar esas claves).
- Quien controle el chat de Telegram vinculado puede aprobar señales de la cuenta ([M9](M09-ALERTS.md)).
- **Bloquear o desactivar una cuenta pausa sus agentes `running`** (no los `stopped` ni los que estén en `error`). Sus reglas de alerta se siguen evaluando y sus posiciones abiertas siguen protegidas. Al reactivar la cuenta, los agentes siguen en pausa.
- La página Auditoría hace `COUNT(*)` sobre el rango filtrado: con muchas filas y filtros sin índice (texto en la ruta) puede ir lenta. Desde 2026-10-27 el volumen baja mucho (sin consultas exitosas) y `purge_http_audit.py` borra lo viejo; las filas guardadas antes de esa fecha siguen ahí hasta correr el script con `--drop-reads`.

## Historial

- **2026-01** — Esquema inicial `users` / `roles` (roles `user`=1, `admin`=2).
- **2026-03** — Se añade `role_id` al `subject` del JWT (bug detectado en M2: las páginas admin redirigían al dashboard).
- **Posterior** — Rol `investor` (id=3) introducido por M10 (retirado); hoy es el participante del fondo común de [M11](M11-FUND.md).
- **2026-10-07** — Defaults de `AUTH_USER_ROLE_ID`/`AUTH_ADMIN_ROLE_ID` en `settings.py` corregidos (1/2, antes invertidos). `GetMeService` lee el rol con `UserRepository.get_role_info()`. Servicios de auth sin `Session`: confirman con `repo.commit()`.
- **2026-10-08** — API headless (/api), páginas migradas a React (frontend/).
- **2026-10-08** — Login solo por OTP: se eliminan login con contraseña, `PATCH /users/me/password`, la página `/#/profile` y `SEED_USERS_PASSWORD`; se elimina la columna `users.password_hash` (migración `c4497f5a0188`).
- **2026-10-08** — Anti-enumeración en el login: se elimina "No encontramos una cuenta con ese correo"; el front avanza siempre al paso del código.
- **2026-10-08** — Dashboard centrado en agentes y sidebar reorganizado (Operar / Explorar); la tarjeta del login dice "Agentes con IA".
- **2026-10-08** — Se quita el lockout de cuenta (migración `9ca3ab02fd7a`) y se reemplaza por rate limit por correo; el correo del OTP sale en segundo plano (sin 502); el 429 dice cuánto esperar.
- **2026-10-19** — Auditoría de seguridad: `APP_ENV` por defecto `production`, `DEV_RETURN_OTP`, `OTP_HMAC_SECRET`, `users.otp_failed_attempts` (máx. `OTP_MAX_FAILED_ATTEMPTS`, migración `218d50385270`), `TRUST_PROXY_HEADERS`, `OriginGuardMiddleware` (CSRF), `/docs` y `/openapi.json` solo en desarrollo, `/health` sin entorno ni error de BD, `X-Request-ID` validado, `X-XSS-Protection: 0`, redacción recursiva en la auditoría + `database/scripts/redact_audit_payloads.py`, `CredentialsCipher` con MultiFernet y `CREDENTIALS_PREVIOUS_KEYS` (fail fast sin clave), `owner_scope` / `is_admin` en `role_guard.py`.
- **2026-10-19** — Vínculo de Telegram: `POST /api/users/me/telegram/link`, `DELETE /api/users/me/telegram`, `telegram_linked` en `GET /api/users/me`, columnas `users.telegram_*` (migración `f51e2dad9c13`), "Conectar Telegram" en el menú de usuario (`TelegramLinkDialog`); tarjeta "Señales por aprobar" en el dashboard.
- **2026-10-20** — Dashboard sin sección "Mercado" (y sin `price-chart.tsx`): el precio, la variación y el régimen pasan a cada tarjeta de agente (`AgentPrice` en [M7](M07-BOTS-SIGNALS.md)).
- **2026-10-20** — El inicio absorbe "Mis agentes": muestra todos los agentes con filtro por estado (antes, hasta 6); `/agents` redirige a `/dashboard`, "Inicio" queda marcado también dentro de un agente (`activePaths`) y sale "Mis agentes" del menú.
- **2026-10-20** — `GET /api/users` (admin) y piezas del front para mostrar el dueño (`OwnerCell`, `useOwners`) en Supervisión.
- **2026-10-20** — Página **Usuarios** (`/admin/users`, Configuración) y `PUT /api/users/{id}/role`: el admin cambia el rol de otros usuarios (no el propio). `GET /api/users` suma `last_login_at`.
- **2026-10-20** — Registro por invitación: `POST /api/users` (`InviteUserService`) + diálogo "Invitar usuario" y correo de bienvenida con enlace.
- **2026-10-20** — Columna `users.notifications_seen_at` (campana de notificaciones de [M9](M09-ALERTS.md), estado de "visto" compartido entre dispositivos) + `UserRepository.set_notifications_seen_at`. La campana vive en la cabecera del shell (`app-shell/layouts/app-shell.tsx`).
- **2026-10-20** — **Perfil propio** (`PUT /api/users/me`, `UpdateProfileService`, diálogo Mi perfil) y **una sesión con aviso**: mensaje `AUTH_SESSION_REVOKED` que nombra el otro dispositivo, mostrado en el diálogo de sesión; aviso en el correo del código si ya hay sesión abierta; refresco de `/users/me` cada 5 min y al volver a la pestaña. Tests `tests/users/test_update_profile_service.py`.
- **2026-10-20** — **Bloquear / desactivar usuarios** (`PUT /api/users/{id}/status`, `UpdateUserStatusService`, menú de acciones + `UserStatusDialog` en Usuarios): revoca la sesión y el OTP pendiente; el guard responde **401** (antes 403 sin texto) a cuentas inactivas para que el front cierre la sesión con el motivo. Sus agentes `running` pasan a `paused` en el mismo commit (decisión del usuario). **Auditoría visible** (`GET /api/audit-logs`, paginado en el servidor, filtros por persona, tipo de evento, fechas, ruta, consultas/cambios y errores; página `/admin/audit` con detalle en `Sheet`), leyendo `http_audit_<año>` con `get_existing_table`. Tests `test_update_user_status_service.py` y `test_list_audit_events_service.py`.
- **2026-10-22** — **Roles del fondo común (F1):** `admin` → `super_admin` (mismo ID), rol `partner` (socio, solo lectura, ID 4), usuarios `user` → `investor` y rol `user` inactivo (migración `87dc7203af68`). `super_admin_required` / `staff_required` / `read_scope` / `write_scope` reemplazan `admin_required` / `is_admin` / `owner_scope` en todas las rutas; escrituras de trading (cuentas, agentes, señales, órdenes, decisiones, análisis) solo super admin; bloqueo del socio en el guard JWT (`read_only_policy.py`, `AUTH_READ_ONLY_ROLE`); invitar/cambiar rol solo a socio o inversor y super admin protegido (`USER_SUPER_ADMIN_PROTECTED`). Front: `useCanManage()`, `ManagerGuard`, sidebar por rol. Tests de usuarios alineados.
- **2026-10-23** — Se retira el grupo **Supervisión** del menú: quedan Fondo, Datos de mercado y Configuración. Sin agentes propios, el socio ve el botón "Ver los agentes del fondo" (`/#/admin/fund-agents`).
- **2026-10-27** — **Auditoría ligera:** `AuditMiddleware` deja de guardar las consultas exitosas (GET/HEAD/OPTIONS < 400) y resume la respuesta (`summarize_response`: `{msg, errorCode}` en éxito; envelope redactado en errores ≤ 10 KB). Script `database/scripts/purge_http_audit.py` (`--older-than-days`, por defecto 180; `--drop-reads`; `--dry-run`). La página Auditoría ajusta su descripción y el filtro ("Cambios y errores" / "Solo consultas con error"). `audit_logs` deja de estar vacía: guarda el historial de los agentes ([M7](M07-BOTS-SIGNALS.md)). Tests de `tests/common/audit/test_audit_middleware.py` alineados.
- **2026-10-26** — Menú: fuera **Mis cuentas** (la billetera es solo la de Binance) y nuevo **Agentes demo** en General (`StaffGuard`, nuevo en `auth/layouts/role-guard.tsx`); Inicio lista los agentes reales ([M7](M07-BOTS-SIGNALS.md)).
- **2026-11-26** — El bot de Telegram del vínculo se configura en la BD ([M12](M12-NOTIFICATIONS.md)): `TelegramLinkService` recibe `NotificationSettingsReader` (fuera `TELEGRAM_BOT_TOKEN`/`TELEGRAM_BOT_USERNAME`); `GET /api/users/me` añade `telegram_available` y `email_notifications`. Menú: **Notificaciones** propio en Administración y **Telegram** sale de Configuración. Auditoría: `bot_token` y `webhook_secret` redactados.
- **2026-11-26** — `GET /api/users/me` añade `telegram_linkable` (el bot lee mensajes: modo de respuestas ≠ `off`); `POST /users/me/telegram/link` devuelve `TELEGRAM_REPLIES_OFF` (503) si no. Ver [M12](M12-NOTIFICATIONS.md).
- **2026-12-09** — **Inicio pasa a ser un resumen** (bienvenida, tarjeta por tipo de agente, billetera o mi inversión, mejores estrategias y reglas) y los agentes reales salen a su propia página `/#/live-agents` ([M7](M07-BOTS-SIGNALS.md)); el menú General queda Inicio · Agentes reales · Agentes sandbox · Agentes demo. Solo frontend.
- **2026-12-16** — **Fix de seguridad (IP del cliente):** se retira `TRUST_PROXY_HEADERS`. `client_ip()` tomaba la primera IP de `X-Forwarded-For`, que el cliente controla (Traefik/Nginx añaden la real al final), así que se podía saltar el rate limit del login por OTP. Ahora la IP la resuelve uvicorn con `FORWARDED_ALLOW_IPS` y la app solo lee `request.client.host`.
