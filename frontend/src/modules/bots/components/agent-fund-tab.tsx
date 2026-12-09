import {
	IconArrowRight,
	IconCoinOff,
	IconLoader2,
	IconPigMoney,
} from '@tabler/icons-react';
import { useCanManage } from '@/modules/auth/hooks/use-can-manage';
import type { Bot } from '@/modules/bots/api/bots.api';
import { PoolPanel } from '@/modules/fund/components/pool-panel';
import { useOpenPoolMutation } from '@/modules/fund/hooks/use-fund-pools-mutations';
import { usePoolByBotQuery } from '@/modules/fund/hooks/use-fund-pools-queries';
import { ErrorAlert } from '@/modules/shared/components/error-alert';
import { getErrorMessage } from '@/modules/shared/lib/get-error-message';
import {
	Alert,
	AlertDescription,
	AlertTitle,
} from '@/modules/ui/components/alert';
import { Button } from '@/modules/ui/components/button';
import { Skeleton } from '@/modules/ui/components/skeleton';
import { toast } from '@/modules/ui/components/toast';

// ======================================================================
// Pestaña Fondo del agente real: abrirlo al fondo, asignarle dinero y
// liquidarlo sin salir de su detalle (la página Administración → Agentes del
// fondo se retiró el 2026-12-01; la vista de todos está en Resumen del fondo). Solo staff: el endpoint lo exige y el socio la ve en
// solo lectura (PoolPanel oculta las acciones).
// ======================================================================

/** Sin pool todavía: botón para abrirlo al fondo, o por qué no se puede. */
function OpenPoolState({
	bot,
	canOpen,
	blockMsg,
}: {
	bot: Bot;
	canOpen: boolean;
	blockMsg: string | null;
}) {
	const canManage = useCanManage();
	const openMutation = useOpenPoolMutation();

	function open() {
		openMutation.mutate(bot.id, {
			onSuccess: () =>
				toast.add({
					title: 'Agente real abierto al fondo',
					description:
						'Asígnale dinero y liquídalo para que empiece a operarlo.',
					type: 'success',
				}),
			onError: (error) =>
				toast.add({
					title: 'No pudimos abrir el agente real al fondo',
					description: getErrorMessage(error),
					type: 'error',
				}),
		});
	}

	if (!canOpen) {
		return (
			<Alert>
				<IconCoinOff />
				<AlertTitle>Este agente no puede recibir dinero del fondo</AlertTitle>
				<AlertDescription>{blockMsg}</AlertDescription>
			</Alert>
		);
	}

	return (
		<div className="flex flex-col items-start gap-3 rounded-xl border border-dashed p-6">
			<span className="flex size-10 items-center justify-center rounded-lg bg-primary/10 text-primary">
				<IconPigMoney className="size-5" />
			</span>
			<div className="flex flex-col gap-1">
				<p className="font-medium">Este agente aún no está en el fondo</p>
				<p className="max-w-xl text-sm text-muted-foreground">
					Ábrelo al fondo para asignarle dinero de los participantes. Mientras
					no tenga dinero asignado, no genera señales.
				</p>
			</div>
			{canManage && (
				<Button onClick={open} disabled={openMutation.isPending}>
					{openMutation.isPending ? (
						<IconLoader2 className="animate-spin" />
					) : (
						<IconPigMoney />
					)}
					Abrir al fondo
				</Button>
			)}
		</div>
	);
}

export function AgentFundTab({ bot }: { bot: Bot }) {
	const statusQuery = usePoolByBotQuery(bot.id, true);

	if (statusQuery.isLoading) {
		return <Skeleton className="h-48 w-full rounded-xl" />;
	}
	if (statusQuery.error || !statusQuery.data) {
		return (
			<ErrorAlert
				title="No pudimos cargar el fondo del agente"
				error={statusQuery.error ?? new Error('Sin datos del fondo.')}
			/>
		);
	}

	const {
		pool,
		can_open: canOpen,
		open_block_msg: blockMsg,
	} = statusQuery.data;
	if (!pool) {
		return <OpenPoolState bot={bot} canOpen={canOpen} blockMsg={blockMsg} />;
	}

	return (
		<PoolPanel
			pool={pool}
			header={
				<p className="max-w-xl text-sm text-muted-foreground">
					El dinero que los participantes tienen en este agente. Lo asignado
					queda en cola y entra al liquidar; con el capital de hoy se calcula el
					1 % de cada operación.
				</p>
			}
		/>
	);
}

/**
 * Aviso en la cabecera de un agente real sin dinero: sin capital en el fondo
 * no genera señales. Comparte la consulta con la pestaña (misma key).
 */
export function AgentFundNotice({
	bot,
	onGoToFund,
}: {
	bot: Bot;
	onGoToFund: () => void;
}) {
	const statusQuery = usePoolByBotQuery(bot.id, true);
	const status = statusQuery.data;
	if (!status) return null;

	const pool = status.pool;
	const noCapital =
		pool === null ? status.can_open : Number(pool.estimated_capital) <= 0;
	if (!noCapital) return null;

	return (
		<Alert>
			<IconCoinOff />
			<AlertTitle>Sin dinero asignado</AlertTitle>
			<AlertDescription className="flex flex-col items-start gap-2">
				<span>
					{pool === null
						? 'Este agente aún no está en el fondo: sin dinero asignado no genera señales.'
						: Number(pool.queued_total) > 0
							? 'Tiene dinero en cola: entra a operar cuando lo liquides. Hasta entonces no genera señales.'
							: 'Este agente no tiene dinero del fondo: sin dinero asignado no genera señales.'}
				</span>
				<Button variant="outline" size="sm" onClick={onGoToFund}>
					Ir a Fondo
					<IconArrowRight />
				</Button>
			</AlertDescription>
		</Alert>
	);
}
