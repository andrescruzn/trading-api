import type {
	BotExecutionMode,
	BotMode,
	BotStatus,
	SignalAction,
	SignalDecisionStatus,
} from '@/modules/bots/api/bots.api';
import {
	BOT_MODE_LABELS,
	BOT_STATUS_LABELS,
	BOT_STATUS_VARIANTS,
	EXECUTION_MODE_LABELS,
	SIGNAL_DECISION_LABELS,
	SIGNAL_DECISION_VARIANTS,
	signalActionLabel,
} from '@/modules/bots/lib/bots-labels';
import { Badge } from '@/modules/ui/components/badge';

export function BotStatusBadge({ status }: { status: BotStatus }) {
	return (
		<Badge variant={BOT_STATUS_VARIANTS[status] ?? 'outline'}>
			{BOT_STATUS_LABELS[status] ?? status}
		</Badge>
	);
}

/**
 * Real va resaltado (dinero de la billetera de Binance); sandbox, con borde
 * (testnet, saldo ficticio); demo, apagado (dinero simulado).
 */
const BOT_MODE_VARIANTS: Record<
	BotMode,
	'destructive' | 'outline' | 'secondary'
> = {
	live: 'destructive',
	sandbox: 'outline',
	paper: 'secondary',
};

export function BotModeBadge({ mode }: { mode: BotMode }) {
	return (
		<Badge variant={BOT_MODE_VARIANTS[mode] ?? 'secondary'}>
			{BOT_MODE_LABELS[mode] ?? mode}
		</Badge>
	);
}

/** Automático resaltado: envía órdenes sin pedir confirmación. */
export function ExecutionModeBadge({ mode }: { mode: BotExecutionMode }) {
	return (
		<Badge variant={mode === 'auto' ? 'default' : 'outline'}>
			{EXECUTION_MODE_LABELS[mode] ?? mode}
		</Badge>
	);
}

/** Estado de la decisión de ejecución; nada para las que no la necesitan. */
export function SignalDecisionBadge({
	status,
}: {
	status: SignalDecisionStatus;
}) {
	if (status === 'not_required') return null;
	return (
		<Badge variant={SIGNAL_DECISION_VARIANTS[status] ?? 'outline'}>
			{SIGNAL_DECISION_LABELS[status] ?? status}
		</Badge>
	);
}

export function SignalActionBadge({
	action,
	entryPrice,
	stopLoss,
}: {
	action: SignalAction;
	entryPrice?: number | null;
	stopLoss?: number | null;
}) {
	const label = signalActionLabel({
		action,
		entry_price: entryPrice,
		stop_loss: stopLoss,
	});
	if (action === 'buy') {
		return (
			<Badge variant="outline" className="border-chart-1/40 text-chart-1">
				{label}
			</Badge>
		);
	}
	return (
		<Badge variant={action === 'sell' ? 'destructive' : 'secondary'}>
			{label}
		</Badge>
	);
}

/**
 * Punto de estado del agente: late mientras está activo (analizando el
 * mercado), fijo cuando está pausado y apagado si está detenido.
 */
export function AgentStatusDot({ status }: { status: BotStatus }) {
	const color =
		status === 'running'
			? 'bg-chart-1'
			: status === 'paused'
				? 'bg-muted-foreground'
				: status === 'error'
					? 'bg-destructive'
					: 'bg-border';
	return (
		<span className="relative flex size-2.5 shrink-0" aria-hidden>
			{status === 'running' && (
				<span className="absolute inline-flex size-full animate-ping rounded-full bg-chart-1 opacity-60" />
			)}
			<span className={`relative inline-flex size-2.5 rounded-full ${color}`} />
		</span>
	);
}
