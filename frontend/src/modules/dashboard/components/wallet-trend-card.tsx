import { IconArrowRight } from '@tabler/icons-react';
import { Link } from '@tanstack/react-router';
import { useMemo } from 'react';
import { useWalletSnapshotsQuery } from '@/modules/accounts/hooks/use-wallet-queries';
import type { FundOverview } from '@/modules/fund/api/fund-overview.api';
import { AreaTrendChart } from '@/modules/shared/components/area-trend-chart';
import { ErrorAlert } from '@/modules/shared/components/error-alert';
import {
	formatCompactNumber,
	formatNumber,
	formatSignedPercentValue,
	toNumber,
} from '@/modules/shared/lib/format';
import { Button } from '@/modules/ui/components/button';
import {
	Card,
	CardAction,
	CardContent,
	CardDescription,
	CardHeader,
	CardTitle,
} from '@/modules/ui/components/card';
import { Skeleton } from '@/modules/ui/components/skeleton';
import { cn } from '@/modules/ui/lib/utils';

/** Fotos de saldo que se dibujan: suficientes para ver la tendencia reciente. */
const SNAPSHOTS_LIMIT = 120;

type WalletTrendCardProps = {
	overview: FundOverview | undefined;
	overviewLoading: boolean;
	overviewError: Error | null;
};

/**
 * Solo staff: cómo ha cambiado el valor de la billetera de Binance y en qué
 * está repartido el dinero del fondo.
 */
export function WalletTrendCard({
	overview,
	overviewLoading,
	overviewError,
}: WalletTrendCardProps) {
	const snapshotsQuery = useWalletSnapshotsQuery(SNAPSHOTS_LIMIT);
	const asset = overview?.asset ?? 'USDT';

	const points = useMemo(
		() =>
			(snapshotsQuery.data ?? []).flatMap((snapshot) => {
				const value = toNumber(snapshot.total_value);
				return value === null ? [] : [{ ts: snapshot.ts, value }];
			}),
		[snapshotsQuery.data],
	);

	// La API las manda de la más reciente a la más antigua.
	const latest = points[0]?.value ?? toNumber(overview?.wallet?.total_value);
	const oldest = points.at(-1)?.value;
	const change =
		latest != null && oldest ? ((latest - oldest) / oldest) * 100 : null;

	return (
		<Card className="h-full">
			<CardHeader>
				<CardDescription>Billetera de Binance</CardDescription>
				<CardTitle className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
					{snapshotsQuery.isLoading && overviewLoading ? (
						<Skeleton className="h-9 w-48" />
					) : (
						<span className="text-3xl font-semibold tracking-tight tabular-nums">
							{latest != null ? `${formatNumber(latest, 2)} ${asset}` : '—'}
						</span>
					)}
					{change !== null && points.length > 1 && (
						<span
							className={cn(
								'rounded-full px-2 py-0.5 text-xs font-medium tabular-nums',
								change > 0 && 'bg-chart-1/15 text-chart-1',
								change < 0 && 'bg-destructive/10 text-destructive',
								change === 0 && 'bg-muted text-muted-foreground',
							)}
						>
							{formatSignedPercentValue(change)} en el período
						</span>
					)}
				</CardTitle>
				<CardAction>
					<Button variant="ghost" size="sm" render={<Link to="/admin/fund" />}>
						Resumen del fondo
						<IconArrowRight />
					</Button>
				</CardAction>
			</CardHeader>

			<CardContent className="flex flex-col gap-6">
				{snapshotsQuery.error ? (
					<ErrorAlert
						title="No pudimos cargar el historial de la billetera"
						error={snapshotsQuery.error}
					/>
				) : snapshotsQuery.isLoading ? (
					<Skeleton className="h-[220px] w-full rounded-xl" />
				) : points.length < 2 ? (
					<p className="flex h-[220px] items-center justify-center rounded-xl border border-dashed px-6 text-center text-sm text-muted-foreground">
						Aún no hay suficientes fotos de saldo para dibujar la tendencia. Se
						toman solas cada pocos minutos.
					</p>
				) : (
					<AreaTrendChart
						points={points}
						ariaLabel="Valor de la billetera de Binance en cada foto de saldo"
						formatValue={(value) => formatCompactNumber(value, 2)}
					/>
				)}

				{overviewError ? (
					<ErrorAlert
						title="No pudimos cargar el resumen del fondo"
						error={overviewError}
					/>
				) : (
					<dl className="grid grid-cols-3 gap-3">
						<FundFigure
							label="En agentes"
							value={overview?.agents_capital}
							asset={asset}
							isLoading={overviewLoading}
						/>
						<FundFigure
							label="Disponible"
							value={overview?.available_total}
							asset={asset}
							isLoading={overviewLoading}
						/>
						<FundFigure
							label="Por asignar"
							value={overview?.pending_total}
							asset={asset}
							isLoading={overviewLoading}
						/>
					</dl>
				)}
			</CardContent>
		</Card>
	);
}

function FundFigure({
	label,
	value,
	asset,
	isLoading,
}: {
	label: string;
	value: string | undefined;
	asset: string;
	isLoading: boolean;
}) {
	return (
		<div className="flex flex-col gap-1 rounded-xl bg-muted/50 px-3 py-2.5">
			<dt className="text-xs text-muted-foreground">{label}</dt>
			<dd className="truncate text-sm font-semibold tabular-nums">
				{isLoading ? (
					<Skeleton className="h-5 w-20" />
				) : (
					`${formatNumber(value, 2)} ${asset}`
				)}
			</dd>
		</div>
	);
}
