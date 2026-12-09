import { createLazyFileRoute } from '@tanstack/react-router';
import { LiveAgentsPage } from '@/modules/bots/pages/live-agents';

// Sin guard de rol: el inversor también ve sus agentes reales.
export const Route = createLazyFileRoute('/_app/live-agents/')({
	component: LiveAgentsPage,
});
