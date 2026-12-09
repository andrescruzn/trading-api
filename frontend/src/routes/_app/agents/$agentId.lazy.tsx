import { createLazyFileRoute } from '@tanstack/react-router';
import { AgentRedirectPage } from '@/modules/bots/pages/agent-redirect';

// Link viejo sin tipo (Telegram o correo): abre el agente bajo la ruta de su tipo.
export const Route = createLazyFileRoute('/_app/agents/$agentId')({
	component: AgentRedirectPage,
});
