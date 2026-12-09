import type { BotMode } from '@/modules/bots/api/bots.api';
import { AgentModeCard } from '@/modules/dashboard/components/agent-mode-card';
import type { AgentModeState } from '@/modules/dashboard/hooks/use-agent-modes';
import type { AgentModeSummary } from '@/modules/dashboard/lib/agent-modes';
import type { FundOverview } from '@/modules/fund/api/fund-overview.api';
import { formatNumber, formatPrice } from '@/modules/shared/lib/format';
import { cn } from '@/modules/ui/lib/utils';

type AgentModesSectionProps = {
	modes: AgentModeState[];
	/** Solo staff: da el valor de la billetera a la tarjeta de reales. */
	overview: FundOverview | undefined;
};

/** Con qué dinero opera cada tipo de agente. */
function moneyFor(
	mode: BotMode,
	summary: AgentModeSummary,
	overview: FundOverview | undefined,
) {
	if (mode === 'live') {
		return overview?.wallet
			? {
					label: 'Billetera de Binance',
					value: `${formatNumber(overview.wallet.total_value, 2)} ${overview.asset}`,
					hint: 'Valor total en la última foto de saldo',
				}
			: {
					label: 'Dinero',
					value: 'Billetera de Binance',
					hint: 'Cada agente opera con lo que le asigna el fondo',
				};
	}
	if (mode === 'sandbox') {
		return {
			label: 'Saldo de prueba',
			value: formatPrice(summary.ownCapital),
			hint: 'Saldo ficticio en la testnet',
		};
	}
	return {
		label: 'Dinero simulado',
		value: formatPrice(summary.ownCapital),
		hint: 'No llega a Binance',
	};
}

/** Los tipos de agente que ve la persona, uno por tarjeta. */
export function AgentModesSection({ modes, overview }: AgentModesSectionProps) {
	return (
		<section className="flex flex-col gap-4">
			<div className="flex flex-col gap-1">
				<h2 className="text-lg font-semibold tracking-tight">Tus agentes</h2>
				<p className="text-sm text-muted-foreground">
					{modes.length > 1
						? 'Cada tipo de agente tiene su propia lista. Abre una para ver sus agentes, señales y órdenes.'
						: 'Abre la lista para ver los agentes, sus señales y sus órdenes.'}
				</p>
			</div>
			<div
				className={cn(
					'grid gap-4',
					modes.length > 1 ? 'md:grid-cols-2 xl:grid-cols-3' : 'md:max-w-md',
				)}
			>
				{modes.map((state, index) => (
					<AgentModeCard
						key={state.mode}
						mode={state.mode}
						summary={state.summary}
						isLoading={state.isLoading}
						error={state.error}
						money={moneyFor(state.mode, state.summary, overview)}
						delayMs={index * 80}
					/>
				))}
			</div>
		</section>
	);
}
