import { createFileRoute } from '@tanstack/react-router';
import { agentDetailSearchSchema } from '@/modules/bots/lib/agent-routes';

export const Route = createFileRoute('/_app/demo-agents/$agentId')({
	validateSearch: agentDetailSearchSchema,
});
