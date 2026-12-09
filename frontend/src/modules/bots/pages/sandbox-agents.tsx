import { IconNetwork, IconPlus } from '@tabler/icons-react';
import { useNavigate } from '@tanstack/react-router';
import { usePageBreadcrumb } from '@/modules/app-shell/hooks/use-page-breadcrumb';
import { useCanManage } from '@/modules/auth/hooks/use-can-manage';
import { AgentsBoard } from '@/modules/bots/components/agents-board';
import { AgentsEmptyState } from '@/modules/bots/components/agents-empty-state';
import { AGENT_ROUTES } from '@/modules/bots/lib/agent-routes';
import { PageListHeader } from '@/modules/shared/components/page-list-header';
import {
	Alert,
	AlertDescription,
	AlertTitle,
} from '@/modules/ui/components/alert';

// Agentes de la testnet de Binance: conviven con los reales y los
// demo. Sus órdenes sí llegan a un exchange (la red de pruebas), así que
// prueban el circuito real completo sin dinero real ni el fondo.
export function SandboxAgentsPage() {
	usePageBreadcrumb([{ label: 'Agentes sandbox' }]);
	const canManage = useCanManage();
	const navigate = useNavigate();

	return (
		<div className="flex flex-col gap-6">
			<PageListHeader
				title="Agentes sandbox"
				description="Agentes que operan en la testnet de Binance: envían órdenes de verdad a la red de pruebas, con saldo ficticio, para probar el circuito real antes de usar dinero."
				actions={[
					{
						label: 'Crear agente sandbox',
						icon: <IconPlus />,
						onClick: () => navigate({ to: AGENT_ROUTES.sandbox.new }),
						hidden: !canManage,
					},
				]}
			/>

			<Alert>
				<IconNetwork />
				<AlertTitle>Testnet de Binance</AlertTitle>
				<AlertDescription>
					Las órdenes de estos agentes llegan a la red de pruebas de Binance: no
					mueven dinero real ni tocan la billetera ni el fondo.
				</AlertDescription>
			</Alert>

			<AgentsBoard
				mode="sandbox"
				emptyState={<AgentsEmptyState mode="sandbox" />}
			/>
		</div>
	);
}
