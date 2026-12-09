import { IconArrowRight, IconTrophy } from '@tabler/icons-react';
import { Link } from '@tanstack/react-router';
import { useState } from 'react';
import type { BotMode } from '@/modules/bots/api/bots.api';
import { BOT_MODE_LABELS } from '@/modules/bots/lib/bots-labels';
import { useStrategyTrackRecordQuery } from '@/modules/orders/hooks/use-orders-queries';
import { ErrorAlert } from '@/modules/shared/components/error-alert';
import { Sparkline } from '@/modules/shared/components/sparkline';
import {
	formatPercent,
	formatSignedPercentValue,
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
import { Tabs, TabsList, TabsTrigger } from '@/modules/ui/components/tabs';
import { cn } from '@/modules/ui/lib/utils';

const TOP_COUNT = 4;

/**
 * Las estrategias con mejor retorno acumulado en las operaciones cerradas
 * (track record). El staff elige el tipo de agente; el inversor ve los
 * reales.
 */
export function TopStrategiesCard({ modes }: { modes: BotMode[] }) {
	const [mode, setMode] = useState<BotMode>(modes[0] ?? 'live');
	const recordQuery = useStrategyTrackRecordQuery(mode);
	const top = [...(recordQuery.data ?? [])]
		.filter((row) => row.trades > 0)
		.sort((a, b) => b.total_return_pct - a.total_return_pct)
		.slice(0, TOP_COUNT);

	return (
		<Card className="h-full">
			<CardHeader>
				<CardTitle className="flex items-center gap-2">
					<IconTrophy className="size-4 text-chart-3" />
					Mejores estrategias
				</CardTitle>
				<CardDescription>
					Retorno acumulado de sus operaciones cerradas.
				</CardDescription>
				<CardAction>
					<Button
						variant="ghost"
						size="sm"
						render={<Link to="/track-record" />}
					>
						Track record
						<IconArrowRight />
					</Button>
				</CardAction>
			</CardHeader>
			<CardContent className="flex flex-col gap-4">
				{modes.length > 1 && (
					<Tabs
						value={mode}
						onValueChange={(value) => setMode(value as BotMode)}
					>
						<TabsList className="w-full">
							{modes.map((option) => (
								<TabsTrigger key={option} value={option} className="flex-1">
									{BOT_MODE_LABELS[option]}
								</TabsTrigger>
							))}
						</TabsList>
					</Tabs>
				)}

				{recordQuery.error ? (
					<ErrorAlert
						title="No pudimos cargar el track record"
						error={recordQuery.error}
					/>
				) : recordQuery.isLoading ? (
					<div className="flex flex-col gap-3">
						{Array.from({ length: 3 }, (_, i) => (
							<Skeleton key={i} className="h-14 w-full rounded-xl" />
						))}
					</div>
				) : top.length === 0 ? (
					<p className="rounded-xl border border-dashed p-8 text-center text-sm text-muted-foreground">
						Aún no hay operaciones cerradas en agentes{' '}
						{BOT_MODE_LABELS[mode].toLowerCase()}.
					</p>
				) : (
					<ol
						className={cn(
							'flex flex-col divide-y transition-opacity',
							recordQuery.isFetching && 'opacity-60',
						)}
					>
						{top.map((row, index) => {
							const tone =
								row.total_return_pct > 0
									? 'up'
									: row.total_return_pct < 0
										? 'down'
										: 'neutral';
							return (
								<li
									key={`${row.strategy_id}-${row.mode}`}
									className="grid grid-cols-[1.5rem_minmax(0,1fr)_5rem_auto] items-center gap-3 py-3 first:pt-0 last:pb-0"
								>
									<span className="text-sm font-semibold text-muted-foreground tabular-nums">
										{index + 1}
									</span>
									<div className="min-w-0">
										<p className="truncate text-sm font-medium">
											{row.strategy_name}
										</p>
										<p className="text-xs text-muted-foreground tabular-nums">
											{row.trades}{' '}
											{row.trades === 1 ? 'operación' : 'operaciones'} · acierto{' '}
											{formatPercent(row.win_rate, 0)}
										</p>
									</div>
									<Sparkline
										values={row.curve.map((point) => point.return_pct)}
										tone={tone}
										showZero
									/>
									<span
										className={cn(
											'text-right text-sm font-semibold tabular-nums',
											tone === 'up' && 'text-chart-1',
											tone === 'down' && 'text-destructive',
										)}
									>
										{formatSignedPercentValue(row.total_return_pct)}
									</span>
								</li>
							);
						})}
					</ol>
				)}
			</CardContent>
		</Card>
	);
}
