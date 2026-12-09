import { createFileRoute, redirect } from '@tanstack/react-router';

// El detalle de un agente del fondo pasó a la pestaña Fondo del agente
// (desde 2026-12-01). La URL vieja solo conoce el pool, no el agente: lleva
// al Resumen del fondo, donde cada agente enlaza a su pestaña Fondo.
export const Route = createFileRoute('/_app/admin/fund-agents/$poolId')({
	beforeLoad: () => {
		throw redirect({ to: '/admin/fund', replace: true });
	},
});
