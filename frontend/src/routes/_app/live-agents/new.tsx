import { createFileRoute } from '@tanstack/react-router';
import { agentNewSearchSchema } from '@/modules/bots/lib/agent-routes';

export const Route = createFileRoute('/_app/live-agents/new')({
	validateSearch: agentNewSearchSchema,
});
