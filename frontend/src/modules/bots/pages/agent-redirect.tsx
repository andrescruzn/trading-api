import { IconArrowLeft } from '@tabler/icons-react';
import { Link, Navigate, useParams, useSearch } from '@tanstack/react-router';
import { usePageBreadcrumb } from '@/modules/app-shell/hooks/use-page-breadcrumb';
import { useBotQuery } from '@/modules/bots/hooks/use-bots-queries';
import { AGENT_ROUTES } from '@/modules/bots/lib/agent-routes';
import { ErrorAlert } from '@/modules/shared/components/error-alert';
import { Button } from '@/modules/ui/components/button';
import { Skeleton } from '@/modules/ui/components/skeleton';

/**
 * `/agents/:id` ya no es una página: la URL no dice el tipo del agente, así
 * que se busca y se abre bajo la ruta de su tipo. Existe para los links
 * viejos (mensajes de Telegram o correo enviados antes del 2026-12-09).
 */
export function AgentRedirectPage() {
	usePageBreadcrumb([{ label: 'Agente' }]);
	const { agentId } = useParams({ strict: false });
	const search = useSearch({ strict: false });
	const id = Number(agentId);
	const botQuery = useBotQuery(Number.isInteger(id) && id > 0 ? id : null);
	const bot = botQuery.data;

	if (bot) {
		return (
			<Navigate
				to={AGENT_ROUTES[bot.mode].detail}
				params={{ agentId: String(bot.id) }}
				search={{ tab: search.tab }}
				replace
			/>
		);
	}

	if (botQuery.isLoading) {
		return <Skeleton className="h-10 w-72" />;
	}

	return (
		<div className="flex flex-col items-start gap-4">
			<ErrorAlert
				title="No pudimos abrir el agente"
				error={botQuery.error ?? new Error('No encontramos ese agente.')}
			/>
			<Button variant="outline" render={<Link to="/dashboard" />}>
				<IconArrowLeft />
				Volver al inicio
			</Button>
		</div>
	);
}
