import { IconPlus, IconWallet } from '@tabler/icons-react';
import { useNavigate } from '@tanstack/react-router';
import { usePageBreadcrumb } from '@/modules/app-shell/hooks/use-page-breadcrumb';
import { useCanManage } from '@/modules/auth/hooks/use-can-manage';
import { AgentsBoard } from '@/modules/bots/components/agents-board';
import { AgentsEmptyState } from '@/modules/bots/components/agents-empty-state';
import { PendingSignalsCard } from '@/modules/bots/components/pending-signals-card';
import { AGENT_ROUTES } from '@/modules/bots/lib/agent-routes';
import { PageListHeader } from '@/modules/shared/components/page-list-header';
import {
	Alert,
	AlertDescription,
	AlertTitle,
} from '@/modules/ui/components/alert';

// Agentes reales: operan con la billetera de Binance y el dinero del fondo.
// Conviven con los sandbox (testnet) y los demo (dinero simulado), cada tipo
// en su propia página. La cola de señales por aprobar va arriba porque casi
// siempre es de estos agentes.
export function LiveAgentsPage() {
	usePageBreadcrumb([{ label: 'Agentes reales' }]);
	const canManage = useCanManage();
	const navigate = useNavigate();

	return (
		<div className="flex flex-col gap-6">
			<PageListHeader
				title="Agentes reales"
				description="Agentes que operan con dinero real: envían órdenes a la billetera de Binance con el capital que les asigna el fondo."
				actions={[
					{
						label: 'Crear agente real',
						icon: <IconPlus />,
						onClick: () => navigate({ to: AGENT_ROUTES.live.new }),
						hidden: !canManage,
					},
				]}
			/>

			<Alert>
				<IconWallet />
				<AlertTitle>Dinero real</AlertTitle>
				<AlertDescription>
					Cada agente opera solo con el dinero que le asignes en su pestaña
					Fondo, y nunca arriesga más del 1 % por operación.
				</AlertDescription>
			</Alert>

			<PendingSignalsCard />

			<AgentsBoard mode="live" emptyState={<AgentsEmptyState mode="live" />} />
		</div>
	);
}
