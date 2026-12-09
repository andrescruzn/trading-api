import { createLazyFileRoute } from '@tanstack/react-router';
import { AgentDetailPage } from '@/modules/bots/pages/agent-detail';

// Sin guard de rol: el inversor también abre sus agentes reales.
export const Route = createLazyFileRoute('/_app/live-agents/$agentId')({
	component: () => <AgentDetailPage mode="live" />,
});
