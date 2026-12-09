import { useHasRole } from '@/modules/auth/hooks/use-has-role';
import { STAFF_ROLES } from '@/modules/auth/lib/roles';
import type { BotMode } from '@/modules/bots/api/bots.api';
import { useBotsByModeQuery } from '@/modules/bots/hooks/use-bots-queries';
import {
	type AgentModeSummary,
	summarizeAgents,
} from '@/modules/dashboard/lib/agent-modes';

type AgentModeState = {
	mode: BotMode;
	summary: AgentModeSummary;
	isLoading: boolean;
	error: Error | null;
};

/**
 * Agentes de cada tipo para Inicio. El staff ve los tres; el inversor, solo
 * los reales (sandbox y demo son páginas de staff y ni se piden). Comparte
 * la caché con las listas de cada tipo: abrir una no vuelve a pedirlos.
 */
function useAgentModes() {
	const isStaff = useHasRole(STAFF_ROLES);
	const live = useBotsByModeQuery('live');
	const sandbox = useBotsByModeQuery('sandbox', { enabled: isStaff });
	const paper = useBotsByModeQuery('paper', { enabled: isStaff });

	const queries = isStaff
		? ([
				['live', live],
				['sandbox', sandbox],
				['paper', paper],
			] as const)
		: ([['live', live]] as const);

	const modes: AgentModeState[] = queries.map(([mode, query]) => ({
		mode,
		summary: summarizeAgents(query.data ?? []),
		isLoading: query.isLoading,
		error: query.error,
	}));

	return {
		isStaff,
		modes,
		isLoading: modes.some((m) => m.isLoading),
		runningTotal: modes.reduce((sum, m) => sum + m.summary.byStatus.running, 0),
		agentsTotal: modes.reduce((sum, m) => sum + m.summary.total, 0),
	};
}

export type { AgentModeState };
export { useAgentModes };
