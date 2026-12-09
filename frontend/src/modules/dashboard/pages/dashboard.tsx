import { usePageBreadcrumb } from '@/modules/app-shell/hooks/use-page-breadcrumb';
import { PendingSignalsCard } from '@/modules/bots/components/pending-signals-card';
import { AgentModesSection } from '@/modules/dashboard/components/agent-modes-section';
import { DashboardHero } from '@/modules/dashboard/components/dashboard-hero';
import { MyInvestmentCard } from '@/modules/dashboard/components/my-investment-card';
import { TopStrategiesCard } from '@/modules/dashboard/components/top-strategies-card';
import { TradingRulesStrip } from '@/modules/dashboard/components/trading-rules-strip';
import { WalletTrendCard } from '@/modules/dashboard/components/wallet-trend-card';
import { useAgentModes } from '@/modules/dashboard/hooks/use-agent-modes';
import { useFundOverviewQuery } from '@/modules/fund/hooks/use-fund-overview-queries';

/**
 * Inicio: resumen de la app. Los agentes ya no se listan aquí: cada tipo
 * (real, sandbox, demo) tiene su página y desde aquí se llega a ellas.
 * El staff ve los tres tipos y la billetera; el inversor, sus agentes reales
 * y su inversión (no se piden endpoints de staff que le darían 403).
 */
export function DashboardPage() {
	usePageBreadcrumb([]);
	const agents = useAgentModes();
	const overviewQuery = useFundOverviewQuery({ enabled: agents.isStaff });

	return (
		<div className="flex flex-col gap-8">
			<DashboardHero
				runningTotal={agents.runningTotal}
				agentsTotal={agents.agentsTotal}
				isLoading={agents.isLoading}
			/>

			<PendingSignalsCard />

			<AgentModesSection modes={agents.modes} overview={overviewQuery.data} />

			<div className="grid gap-4 lg:grid-cols-5">
				<div className="lg:col-span-3">
					{agents.isStaff ? (
						<WalletTrendCard
							overview={overviewQuery.data}
							overviewLoading={overviewQuery.isLoading}
							overviewError={overviewQuery.error}
						/>
					) : (
						<MyInvestmentCard />
					)}
				</div>
				<div className="lg:col-span-2">
					<TopStrategiesCard modes={agents.modes.map((m) => m.mode)} />
				</div>
			</div>

			<TradingRulesStrip />
		</div>
	);
}
