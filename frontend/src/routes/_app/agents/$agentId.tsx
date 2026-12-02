import { createFileRoute } from '@tanstack/react-router';
import { z } from 'zod';

// `?tab=` abre una pestaña del detalle (p. ej. `fund` desde Resumen del fondo).
const agentDetailSearchSchema = z.object({
	tab: z
		.enum([
			'signals',
			'orders',
			'positions',
			'performance',
			'fund',
			'market',
			'config',
			'history',
		])
		.optional()
		.catch(undefined),
});

export const Route = createFileRoute('/_app/agents/$agentId')({
	validateSearch: agentDetailSearchSchema,
});
