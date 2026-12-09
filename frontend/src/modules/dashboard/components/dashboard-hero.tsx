import { IconArrowRight, IconPlus } from '@tabler/icons-react';
import { Link } from '@tanstack/react-router';
import { useAuth } from '@/modules/auth/hooks/use-auth';
import { useCanManage } from '@/modules/auth/hooks/use-can-manage';
import { AGENT_ROUTES } from '@/modules/bots/lib/agent-routes';
import { greetingFor } from '@/modules/dashboard/lib/agent-modes';
import {
	appHourNow,
	formatDateTime,
	formatTodayLong,
} from '@/modules/shared/lib/format';
import { Button } from '@/modules/ui/components/button';
import { Skeleton } from '@/modules/ui/components/skeleton';
import { cn } from '@/modules/ui/lib/utils';

type DashboardHeroProps = {
	/** Agentes analizando ahora, sumando los tipos que ve la persona. */
	runningTotal: number;
	agentsTotal: number;
	isLoading: boolean;
};

/**
 * Bienvenida de Inicio: saludo, fecha y cuántos agentes están trabajando.
 * Los halos de color son decorativos (mismo recurso que la bienvenida de
 * agentes) y solo usan tokens de la paleta.
 */
export function DashboardHero({
	runningTotal,
	agentsTotal,
	isLoading,
}: DashboardHeroProps) {
	const { user } = useAuth();
	const canManage = useCanManage();
	const displayName =
		user?.full_name?.trim().split(/\s+/)[0] || user?.email.split('@')[0];
	const today = formatTodayLong();

	return (
		<section className="relative overflow-hidden rounded-3xl border bg-card px-6 py-8 sm:px-10 sm:py-10">
			<div
				aria-hidden
				className="pointer-events-none absolute -top-32 -right-20 size-80 rounded-full bg-primary/15 blur-3xl"
			/>
			<div
				aria-hidden
				className="pointer-events-none absolute -bottom-36 left-1/3 size-72 rounded-full bg-chart-2/10 blur-3xl"
			/>
			<div
				aria-hidden
				className="pointer-events-none absolute inset-0 bg-[radial-gradient(var(--color-border)_1px,transparent_1px)] [mask-image:linear-gradient(to_bottom,black,transparent)] bg-size-[22px_22px] opacity-60"
			/>

			<div className="relative flex flex-col gap-8 lg:flex-row lg:items-end lg:justify-between">
				<div className="flex max-w-2xl flex-col gap-3">
					<p className="text-sm font-medium text-muted-foreground first-letter:uppercase">
						{today}
					</p>
					<h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
						{greetingFor(appHourNow())}, {displayName}
					</h1>
					<p className="text-muted-foreground">
						Este es el resumen de tus agentes y del fondo. El sistema solo
						propone operaciones que pasan reglas objetivas.
					</p>

					<div className="flex flex-wrap items-center gap-2 pt-1">
						{isLoading ? (
							<Skeleton className="h-8 w-56 rounded-full" />
						) : (
							<RunningPill running={runningTotal} total={agentsTotal} />
						)}
						{user?.last_login_at && (
							<span className="text-xs text-muted-foreground">
								Último ingreso: {formatDateTime(user.last_login_at)}
							</span>
						)}
					</div>
				</div>

				<div className="flex flex-wrap gap-2">
					<Button variant="outline" render={<Link to="/live-agents" />}>
						Ver agentes reales
						<IconArrowRight />
					</Button>
					{canManage && (
						<Button render={<Link to={AGENT_ROUTES.live.new} />}>
							<IconPlus />
							Crear agente real
						</Button>
					)}
				</div>
			</div>
		</section>
	);
}

/** Píldora de estado: punto que late mientras haya agentes analizando. */
function RunningPill({ running, total }: { running: number; total: number }) {
	const isLive = running > 0;
	const text =
		total === 0
			? 'Aún no hay agentes'
			: isLive
				? `${running} de ${total} ${total === 1 ? 'agente analiza' : 'agentes analizan'} el mercado ahora`
				: 'Ningún agente está analizando ahora';

	return (
		<span className="inline-flex items-center gap-2 rounded-full border bg-background/70 px-3 py-1.5 text-sm font-medium backdrop-blur">
			<span className="relative flex size-2.5">
				{isLive && (
					<span className="absolute inline-flex size-full animate-ping rounded-full bg-chart-1 opacity-60" />
				)}
				<span
					className={cn(
						'relative inline-flex size-2.5 rounded-full',
						isLive ? 'bg-chart-1' : 'bg-muted-foreground/50',
					)}
				/>
			</span>
			{text}
		</span>
	);
}
