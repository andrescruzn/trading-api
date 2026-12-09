import { IconArrowUpRight } from '@tabler/icons-react';
import { Link } from '@tanstack/react-router';
import type { ReactNode } from 'react';
import type { BotMode } from '@/modules/bots/api/bots.api';
import {
	AGENT_MODE_META,
	type AgentModeSummary,
	STATUS_SEGMENTS,
} from '@/modules/dashboard/lib/agent-modes';
import { ErrorAlert } from '@/modules/shared/components/error-alert';
import { Skeleton } from '@/modules/ui/components/skeleton';
import { cn } from '@/modules/ui/lib/utils';

type AgentModeCardProps = {
	mode: BotMode;
	summary: AgentModeSummary;
	isLoading: boolean;
	error: Error | null;
	/** Con qué dinero opera este tipo (monto o texto). */
	money: { label: string; value: ReactNode; hint?: string };
	/** Retraso de la animación de entrada, para escalonar las tarjetas. */
	delayMs?: number;
};

/**
 * Un tipo de agente (real, sandbox o demo) de un vistazo: cuántos hay, en qué
 * estado y con qué dinero. Toda la tarjeta lleva a su lista.
 */
export function AgentModeCard({
	mode,
	summary,
	isLoading,
	error,
	money,
	delayMs = 0,
}: AgentModeCardProps) {
	const meta = AGENT_MODE_META[mode];
	const Icon = meta.icon;

	return (
		<Link
			to={meta.href}
			aria-label={`${meta.title}: ver la lista`}
			className="group relative flex animate-in flex-col overflow-hidden rounded-2xl border bg-card p-5 outline-none transition-all duration-200 fade-in slide-in-from-bottom-2 fill-mode-both hover:-translate-y-0.5 hover:border-foreground/20 hover:shadow-md focus-visible:ring-2 focus-visible:ring-ring"
			style={{ animationDelay: `${delayMs}ms` }}
		>
			<div
				aria-hidden
				className={cn(
					'pointer-events-none absolute -top-16 -right-16 size-40 rounded-full opacity-0 blur-2xl transition-opacity duration-300 group-hover:opacity-100',
					meta.glow,
				)}
			/>

			<div className="relative flex items-start justify-between gap-3">
				<div className="flex items-center gap-3">
					<span
						className={cn(
							'flex size-10 items-center justify-center rounded-xl',
							meta.tile,
						)}
					>
						<Icon className="size-5" />
					</span>
					<div>
						<h3 className="font-semibold leading-tight">{meta.title}</h3>
						<p className="text-xs text-muted-foreground">{meta.description}</p>
					</div>
				</div>
				<IconArrowUpRight className="size-4 shrink-0 text-muted-foreground transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-foreground" />
			</div>

			<div className="relative mt-5 flex flex-1 flex-col gap-4">
				{error ? (
					<ErrorAlert title="No pudimos cargar estos agentes" error={error} />
				) : isLoading ? (
					<div className="flex flex-col gap-3">
						<Skeleton className="h-9 w-24" />
						<Skeleton className="h-2 w-full rounded-full" />
						<Skeleton className="h-4 w-3/4" />
					</div>
				) : (
					<>
						<div className="flex items-baseline gap-2">
							<span className="text-4xl font-semibold tracking-tight tabular-nums">
								{summary.total}
							</span>
							<span className="text-sm text-muted-foreground">
								{summary.total === 1 ? 'agente' : 'agentes'} · {summary.active}{' '}
								{summary.active === 1 ? 'activo' : 'activos'}
							</span>
						</div>
						<StatusBar summary={summary} />
					</>
				)}

				<div className="mt-auto flex items-end justify-between gap-3 border-t pt-4">
					<div className="min-w-0">
						<p className="text-xs text-muted-foreground">{money.label}</p>
						<p className="truncate font-semibold tabular-nums">{money.value}</p>
					</div>
					{money.hint && (
						<p className="max-w-[45%] text-right text-xs text-muted-foreground">
							{money.hint}
						</p>
					)}
				</div>
			</div>
		</Link>
	);
}

/**
 * Barra apilada por estado con su leyenda: el color nunca va solo, cada
 * segmento tiene etiqueta y número. Con 2 px de separación entre segmentos.
 */
function StatusBar({ summary }: { summary: AgentModeSummary }) {
	const segments = STATUS_SEGMENTS.filter(
		(segment) => summary.byStatus[segment.status] > 0,
	);

	if (summary.total === 0) {
		return (
			<div className="flex flex-col gap-2">
				<div className="h-2 rounded-full bg-muted" />
				<p className="text-xs text-muted-foreground">
					Aún no hay agentes de este tipo.
				</p>
			</div>
		);
	}

	return (
		<div className="flex flex-col gap-2">
			<div
				className="flex h-2 gap-0.5 overflow-hidden rounded-full"
				role="img"
				aria-label={segments
					.map((s) => `${s.label}: ${summary.byStatus[s.status]}`)
					.join(', ')}
			>
				{segments.map((segment) => (
					<span
						key={segment.status}
						className={cn('h-full rounded-full', segment.bar)}
						style={{ flexGrow: summary.byStatus[segment.status] }}
					/>
				))}
			</div>
			<ul className="flex flex-wrap gap-x-3 gap-y-1 text-xs text-muted-foreground">
				{segments.map((segment) => (
					<li key={segment.status} className="flex items-center gap-1.5">
						<span className={cn('size-2 rounded-full', segment.bar)} />
						{segment.label}
						<span className="font-medium text-foreground tabular-nums">
							{summary.byStatus[segment.status]}
						</span>
					</li>
				))}
			</ul>
		</div>
	);
}
