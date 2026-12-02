import { IconArrowLeft } from '@tabler/icons-react';
import { getRouteApi, Link } from '@tanstack/react-router';
import { usePageBreadcrumb } from '@/modules/app-shell/hooks/use-page-breadcrumb';
import { BotStatusBadge } from '@/modules/bots/components/bot-badges';
import { PoolPanel } from '@/modules/fund/components/pool-panel';
import { usePoolQuery } from '@/modules/fund/hooks/use-fund-pools-queries';
import { ErrorAlert } from '@/modules/shared/components/error-alert';
import { Button } from '@/modules/ui/components/button';
import { Skeleton } from '@/modules/ui/components/skeleton';

const routeApi = getRouteApi('/_app/admin/fund-agents/$poolId');

// Vista global del fondo de un agente. Lo mismo se maneja desde la pestaña
// Fondo del detalle del agente (`PoolPanel` compartido).
export function AdminFundAgentDetailPage() {
	const { poolId } = routeApi.useParams();
	const id = Number(poolId);
	const poolQuery = usePoolQuery(Number.isInteger(id) && id > 0 ? id : null);
	const pool = poolQuery.data;

	usePageBreadcrumb([
		{ label: 'Administración' },
		{ label: 'Agentes del fondo', href: '/admin/fund-agents' },
		{ label: pool?.agent?.name ?? 'Agente' },
	]);

	if (poolQuery.isLoading) {
		return (
			<div className="flex flex-col gap-6">
				<Skeleton className="h-10 w-72" />
				<Skeleton className="h-32 w-full" />
			</div>
		);
	}
	if (!pool) {
		return (
			<div className="flex flex-col items-start gap-4">
				<ErrorAlert
					title="No pudimos abrir el agente del fondo"
					error={
						poolQuery.error ?? new Error('No encontramos ese agente del fondo.')
					}
				/>
				<Button variant="outline" render={<Link to="/admin/fund-agents" />}>
					<IconArrowLeft />
					Volver a los agentes del fondo
				</Button>
			</div>
		);
	}

	return (
		<PoolPanel
			pool={pool}
			header={
				<>
					<h1 className="text-2xl font-semibold tracking-tight">
						{pool.agent?.name ?? `Agente #${pool.bot_id}`}
					</h1>
					<div className="flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
						{pool.agent && <BotStatusBadge status={pool.agent.status} />}
						<span className="font-mono text-foreground">
							{pool.agent?.symbol}
						</span>
						<span aria-hidden>·</span>
						<Link
							to="/agents/$agentId"
							params={{ agentId: String(pool.bot_id) }}
							className="underline-offset-4 hover:underline"
						>
							Ver el agente
						</Link>
					</div>
				</>
			}
		/>
	);
}
