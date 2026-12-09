import { createLazyFileRoute } from '@tanstack/react-router';
import { ManagerGuard } from '@/modules/auth/layouts/role-guard';
import { AgentNewPage } from '@/modules/bots/pages/agent-new';

// Asistente de un agente sandbox: solo super admin.
export const Route = createLazyFileRoute('/_app/sandbox-agents/new')({
	component: () => (
		<ManagerGuard>
			<AgentNewPage mode="sandbox" />
		</ManagerGuard>
	),
});
