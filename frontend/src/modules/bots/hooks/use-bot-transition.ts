import type { Bot, BotMode, BotTransition } from '@/modules/bots/api/bots.api';
import { useTransitionBotMutation } from '@/modules/bots/hooks/use-bots-mutations';
import { agentNoun, agentNounTitle } from '@/modules/bots/lib/bots-labels';
import { getErrorMessage } from '@/modules/shared/lib/get-error-message';
import { toast } from '@/modules/ui/components/toast';

const TRANSITION_VERBS: Record<
	BotTransition,
	{ done: string; infinitive: string }
> = {
	start: { done: 'iniciado', infinitive: 'iniciar' },
	pause: { done: 'pausado', infinitive: 'pausar' },
	stop: { done: 'detenido', infinitive: 'detener' },
};

/** `Agente real iniciado` / `No pudimos iniciar el agente real`. */
function transitionCopy(transition: BotTransition, mode: BotMode) {
	const verb = TRANSITION_VERBS[transition];
	return {
		success: `${agentNounTitle(mode)} ${verb.done}`,
		error: `No pudimos ${verb.infinitive} el ${agentNoun(mode)}`,
	};
}

/**
 * Iniciar, pausar o detener un agente con sus toasts. Lo comparten el menú
 * de la tabla, las tarjetas y la cabecera del detalle.
 */
function useBotTransition(bot: Pick<Bot, 'id' | 'mode'>) {
	const mutation = useTransitionBotMutation();

	function run(transition: BotTransition, onDone?: () => void) {
		const copy = transitionCopy(transition, bot.mode);
		mutation.mutate(
			{ id: bot.id, transition },
			{
				onSuccess: () => {
					toast.add({
						title: copy.success,
						type: 'success',
					});
					onDone?.();
				},
				onError: (error) =>
					toast.add({
						title: copy.error,
						description: getErrorMessage(error),
						type: 'error',
					}),
			},
		);
	}

	return {
		run,
		isPending: mutation.isPending,
		/** Transición en curso, para mostrar el spinner en su botón. */
		pendingTransition: mutation.isPending
			? mutation.variables?.transition
			: undefined,
	};
}

export { useBotTransition };
