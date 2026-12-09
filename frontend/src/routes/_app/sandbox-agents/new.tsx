import { createFileRoute } from '@tanstack/react-router';
import { agentNewSearchSchema } from '@/modules/bots/lib/agent-routes';

export const Route = createFileRoute('/_app/sandbox-agents/new')({
	validateSearch: agentNewSearchSchema,
});
