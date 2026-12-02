import { createFileRoute, redirect } from '@tanstack/react-router';

// El fondo de cada agente vive en su pestaña Fondo (desde 2026-12-01); la
// vista de todos los agentes con su capital está en Resumen del fondo.
export const Route = createFileRoute('/_app/admin/fund-agents/')({
	beforeLoad: () => {
		throw redirect({ to: '/admin/fund', replace: true });
	},
});
