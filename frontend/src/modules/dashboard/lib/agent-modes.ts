import {
	IconFlask,
	IconNetwork,
	IconWallet,
	type TablerIcon,
} from '@tabler/icons-react';
import type { Bot, BotMode, BotStatus } from '@/modules/bots/api/bots.api';

/** Orden en el que se muestran los tipos de agente en Inicio. */
const AGENT_MODES: BotMode[] = ['live', 'sandbox', 'paper'];

type AgentListPath = '/live-agents' | '/sandbox-agents' | '/demo-agents';

/**
 * Lo que distingue a cada tipo de agente en Inicio: nombre, lista a la que
 * lleva y color de acento (clases literales para que Tailwind las genere).
 */
const AGENT_MODE_META: Record<
	BotMode,
	{
		title: string;
		description: string;
		href: AgentListPath;
		icon: TablerIcon;
		/** Fondo y texto del ícono. */
		tile: string;
		/** Halo decorativo de la tarjeta. */
		glow: string;
	}
> = {
	live: {
		title: 'Agentes reales',
		description: 'Operan con la billetera de Binance y el dinero del fondo.',
		href: '/live-agents',
		icon: IconWallet,
		tile: 'bg-primary/10 text-primary',
		glow: 'bg-primary/15',
	},
	sandbox: {
		title: 'Agentes sandbox',
		description: 'Envían órdenes a la testnet de Binance, con saldo ficticio.',
		href: '/sandbox-agents',
		icon: IconNetwork,
		tile: 'bg-chart-2/15 text-chart-2',
		glow: 'bg-chart-2/15',
	},
	paper: {
		title: 'Agentes demo',
		description: 'Prueban estrategias con dinero simulado, sin tocar Binance.',
		href: '/demo-agents',
		icon: IconFlask,
		tile: 'bg-chart-4/15 text-chart-4',
		glow: 'bg-chart-4/15',
	},
};

/**
 * Estados en la barra de cada tipo. Usan los colores de estado (verde =
 * analizando, ámbar = en pausa, rojo = error) y siempre van con su etiqueta.
 */
const STATUS_SEGMENTS: {
	status: BotStatus;
	label: string;
	bar: string;
}[] = [
	{ status: 'running', label: 'Analizando', bar: 'bg-chart-1' },
	{ status: 'paused', label: 'En pausa', bar: 'bg-chart-3' },
	{ status: 'stopped', label: 'Detenidos', bar: 'bg-muted-foreground/35' },
	{ status: 'error', label: 'Con error', bar: 'bg-destructive' },
];

type AgentModeSummary = {
	total: number;
	/** Analizando o en pausa. */
	active: number;
	byStatus: Record<BotStatus, number>;
	/** Suma de los montos propios (sandbox y demo); 0 en los reales. */
	ownCapital: number;
};

function summarizeAgents(bots: Bot[]): AgentModeSummary {
	const byStatus: Record<BotStatus, number> = {
		running: 0,
		paused: 0,
		stopped: 0,
		error: 0,
	};
	let ownCapital = 0;
	for (const bot of bots) {
		byStatus[bot.status] = (byStatus[bot.status] ?? 0) + 1;
		ownCapital += Number(bot.demo_capital ?? 0);
	}
	return {
		total: bots.length,
		active: byStatus.running + byStatus.paused,
		byStatus,
		ownCapital,
	};
}

/** Saludo según la hora de Colombia. */
function greetingFor(hour: number): string {
	if (hour < 12) return 'Buenos días';
	if (hour < 19) return 'Buenas tardes';
	return 'Buenas noches';
}

export type { AgentModeSummary };
export {
	AGENT_MODE_META,
	AGENT_MODES,
	greetingFor,
	STATUS_SEGMENTS,
	summarizeAgents,
};
