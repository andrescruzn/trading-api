import { createLazyFileRoute } from '@tanstack/react-router';
import { StaffGuard } from '@/modules/auth/layouts/role-guard';
import { AgentDetailPage } from '@/modules/bots/pages/agent-detail';

export const Route = createLazyFileRoute('/_app/demo-agents/$agentId')({
	component: () => (
		<StaffGuard>
			<AgentDetailPage mode="paper" />
		</StaffGuard>
	),
});
