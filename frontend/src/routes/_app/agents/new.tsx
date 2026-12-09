import { createFileRoute, redirect } from '@tanstack/react-router';
import { z } from 'zod';
import { AGENT_ROUTES } from '@/modules/bots/lib/agent-routes';

// URL vieja del asistente: cada tipo tiene ahora el suyo
// (`/live-agents/new`, `/sandbox-agents/new`, `/demo-agents/new`).
const legacyNewSearchSchema = z.object({
	symbol_id: z.coerce.number().int().positive().optional().catch(undefined),
	strategy_id: z.coerce.number().int().positive().optional().catch(undefined),
	mode: z.enum(['live', 'sandbox', 'paper']).optional().catch(undefined),
});

export const Route = createFileRoute('/_app/agents/new')({
	validateSearch: legacyNewSearchSchema,
	beforeLoad: ({ search }) => {
		const { mode, ...rest } = search;
		throw redirect({
			to: AGENT_ROUTES[mode ?? 'live'].new,
			search: rest,
			replace: true,
		});
	},
});
