import { createLazyFileRoute } from '@tanstack/react-router';
import { StaffGuard } from '@/modules/auth/layouts/role-guard';
import { SandboxAgentsPage } from '@/modules/bots/pages/sandbox-agents';

export const Route = createLazyFileRoute('/_app/sandbox-agents/')({
	component: () => (
		<StaffGuard>
			<SandboxAgentsPage />
		</StaffGuard>
	),
});
