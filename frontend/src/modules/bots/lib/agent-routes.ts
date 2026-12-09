import { z } from 'zod';
import type { BotMode } from '@/modules/bots/api/bots.api';

/**
 * Cada tipo de agente vive bajo su propia ruta: lista, asistente y detalle.
 * Los links se arman siempre desde aquí, nunca escribiendo la URL a mano.
 *
 *   real    → /live-agents     · /live-agents/new     · /live-agents/:id
 *   sandbox → /sandbox-agents  · /sandbox-agents/new  · /sandbox-agents/:id
 *   demo    → /demo-agents     · /demo-agents/new     · /demo-agents/:id
 *
 * `/agents/:id` queda solo para links viejos (mensajes de Telegram o correo
 * enviados antes del 2026-12-09): busca el agente y redirige a la ruta de su
 * tipo. Los avisos nuevos ya enlazan a la ruta del tipo: el backend las
 * arma con `_AGENT_ROUTE_BY_MODE`
 * (`alerts/services/telegram/signal_approval_notifier.py`); si cambia una
 * ruta aquí, cambiarla también allá.
 */
const AGENT_ROUTES = {
	live: {
		list: '/live-agents',
		new: '/live-agents/new',
		detail: '/live-agents/$agentId',
	},
	sandbox: {
		list: '/sandbox-agents',
		new: '/sandbox-agents/new',
		detail: '/sandbox-agents/$agentId',
	},
	paper: {
		list: '/demo-agents',
		new: '/demo-agents/new',
		detail: '/demo-agents/$agentId',
	},
} as const satisfies Record<
	BotMode,
	{ list: string; new: string; detail: string }
>;

const AGENT_DETAIL_TABS = [
	'signals',
	'orders',
	'positions',
	'performance',
	'fund',
	'market',
	'config',
	'history',
] as const;

/** `?tab=` abre una pestaña del detalle (p. ej. `fund` desde Resumen del fondo). */
const agentDetailSearchSchema = z.object({
	tab: z.enum(AGENT_DETAIL_TABS).optional().catch(undefined),
});

/**
 * `?symbol_id=` llega desde "Crear agente" en Explorar mercados;
 * `?strategy_id=`, desde una recomendación de la IA. El tipo lo da la ruta.
 */
const agentNewSearchSchema = z.object({
	symbol_id: z.coerce.number().int().positive().optional().catch(undefined),
	strategy_id: z.coerce.number().int().positive().optional().catch(undefined),
});

type AgentDetailTab = (typeof AGENT_DETAIL_TABS)[number];

export type { AgentDetailTab };
export { AGENT_ROUTES, agentDetailSearchSchema, agentNewSearchSchema };
