import { createLazyFileRoute } from '@tanstack/react-router';
import { ManagerGuard } from '@/modules/auth/layouts/role-guard';
import { AgentNewPage } from '@/modules/bots/pages/agent-new';

// Asistente de un agente demo: solo super admin.
export const Route = createLazyFileRoute('/_app/demo-agents/new')({
	component: () => (
		<ManagerGuard>
			<AgentNewPage mode="paper" />
		</ManagerGuard>
	),
});
