import { createFileRoute, redirect } from '@tanstack/react-router';

// Sin tipo en la URL: se abre la lista de agentes reales (cada tipo tiene la suya).
export const Route = createFileRoute('/_app/agents/')({
	beforeLoad: () => {
		throw redirect({ to: '/live-agents', replace: true });
	},
});
