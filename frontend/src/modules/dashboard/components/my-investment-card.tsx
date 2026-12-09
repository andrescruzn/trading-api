import { IconArrowRight } from '@tabler/icons-react';
import { Link } from '@tanstack/react-router';
import { useMySummaryQuery } from '@/modules/fund/hooks/use-fund-overview-queries';
import { useDepositInfoQuery } from '@/modules/fund/hooks/use-fund-queries';
import { ErrorAlert } from '@/modules/shared/components/error-alert';
import { formatNumber, toNumber } from '@/modules/shared/lib/format';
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

/**
 * Para el inversor: cuánto tiene en los agentes y cuánto ha ganado. Lo de los
 * agentes vale lo de su última liquidación (igual que en "Mi saldo").
 */
export function MyInvestmentCard() {
	const summaryQuery = useMySummaryQuery();
	const infoQuery = useDepositInfoQuery();
	const asset = infoQuery.data?.asset ?? 'USDT';
	const summary = summaryQuery.data;

	return (
		<Card className="h-full">
			<CardHeader>
				<CardDescription>Mi inversión en los agentes</CardDescription>
				<CardTitle>
					{summaryQuery.isLoading ? (
						<Skeleton className="h-9 w-48" />
					) : (
						<span className="text-3xl font-semibold tracking-tight tabular-nums">
							{summary
								? `${formatNumber(summary.in_agents_value, 2)} ${asset}`
								: '—'}
						</span>
					)}
				</CardTitle>
				<CardAction>
					<Button variant="ghost" size="sm" render={<Link to="/my-fund" />}>
						Mi saldo
						<IconArrowRight />
					</Button>
				</CardAction>
			</CardHeader>
			<CardContent>
				{summaryQuery.error ? (
					<ErrorAlert
						title="No pudimos cargar tu resumen"
						error={summaryQuery.error}
					/>
				) : (
					<dl className="grid gap-3 sm:grid-cols-3">
						<Figure
							label="Aportaste"
							value={summary?.in_agents_cost}
							asset={asset}
							isLoading={summaryQuery.isLoading}
						/>
						<Figure
							label="Resultado en los agentes"
							value={summary?.unrealized_gain}
							asset={asset}
							isLoading={summaryQuery.isLoading}
							signed
						/>
						<Figure
							label="Total ganado"
							value={summary?.total_earned}
							asset={asset}
							isLoading={summaryQuery.isLoading}
							signed
						/>
					</dl>
				)}
			</CardContent>
		</Card>
	);
}

function Figure({
	label,
	value,
	asset,
	isLoading,
	signed = false,
}: {
	label: string;
	value: string | undefined;
	asset: string;
	isLoading: boolean;
	/** Ganancia o pérdida: con signo y en verde o rojo. */
	signed?: boolean;
}) {
	const number = toNumber(value) ?? 0;
	const sign = signed && number > 0 ? '+' : '';
	return (
		<div className="flex flex-col gap-1 rounded-xl bg-muted/50 px-3 py-2.5">
			<dt className="text-xs text-muted-foreground">{label}</dt>
			<dd
				className={cn(
					'truncate text-sm font-semibold tabular-nums',
					signed && number > 0 && 'text-chart-1',
					signed && number < 0 && 'text-destructive',
				)}
			>
				{isLoading ? (
					<Skeleton className="h-5 w-20" />
				) : (
					`${sign}${formatNumber(value, 2)} ${asset}`
				)}
			</dd>
		</div>
	);
}
