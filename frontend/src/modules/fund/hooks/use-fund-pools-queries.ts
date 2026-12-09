import { useQuery } from '@tanstack/react-query';
import {
	getPoolByBot,
	getSettlementPreview,
	listMyParticipations,
} from '@/modules/fund/api/fund.api';

const POOLS_QUERY_KEY = ['fund-pools'] as const;
const SETTLEMENT_PREVIEW_QUERY_KEY = ['fund-settlement-preview'] as const;
const PARTICIPATIONS_QUERY_KEY = ['fund-my-participations'] as const;

// El capital estimado cambia con cada operación del agente
const POOLS_REFETCH_MS = 60_000;

/**
 * El fondo desde la pestaña Fondo del agente. Cuelga de `POOLS_QUERY_KEY`:
 * abrir, asignar, liquidar o sacar dinero ya la invalidan.
 */
function usePoolByBotQuery(botId: number, enabled: boolean) {
	return useQuery({
		queryKey: [...POOLS_QUERY_KEY, 'by-bot', botId],
		queryFn: () => getPoolByBot(botId),
		enabled,
		refetchInterval: POOLS_REFETCH_MS,
	});
}

/** Se recalcula cada vez que se abre el diálogo de liquidar. */
function useSettlementPreviewQuery(poolId: number | null, enabled: boolean) {
	return useQuery({
		queryKey: [...SETTLEMENT_PREVIEW_QUERY_KEY, poolId],
		queryFn: () => getSettlementPreview(poolId as number),
		enabled: enabled && !!poolId,
		staleTime: 0,
	});
}

function useMyParticipationsQuery() {
	return useQuery({
		queryKey: PARTICIPATIONS_QUERY_KEY,
		queryFn: listMyParticipations,
		refetchInterval: POOLS_REFETCH_MS,
	});
}

export {
	PARTICIPATIONS_QUERY_KEY,
	POOLS_QUERY_KEY,
	SETTLEMENT_PREVIEW_QUERY_KEY,
	useMyParticipationsQuery,
	usePoolByBotQuery,
	useSettlementPreviewQuery,
};
