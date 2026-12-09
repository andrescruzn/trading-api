import { createFileRoute } from '@tanstack/react-router';
import { agentDetailSearchSchema } from '@/modules/bots/lib/agent-routes';

// Solo redirige (ver `AgentRedirectPage`); conserva `?tab=`.
export const Route = createFileRoute('/_app/agents/$agentId')({
	validateSearch: agentDetailSearchSchema,
});
