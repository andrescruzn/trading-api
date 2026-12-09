import {
	IconChartLine,
	IconRuler2,
	IconShieldCheck,
	IconTarget,
} from '@tabler/icons-react';

/** Las reglas de negocio que toda operación cumple, en lenguaje simple. */
const RULES = [
	{
		icon: IconChartLine,
		title: 'Régimen del mercado',
		text: 'Cada estrategia opera solo en el régimen que declara: tendencia o lateral.',
	},
	{
		icon: IconShieldCheck,
		title: 'Máximo 1 % de riesgo',
		text: 'Ninguna operación arriesga más del 1 % del capital del agente.',
	},
	{
		icon: IconRuler2,
		title: 'Tamaño calculado',
		text: 'Capital × riesgo ÷ distancia entre la entrada y el stop loss.',
	},
	{
		icon: IconTarget,
		title: 'Riesgo/beneficio 2:1',
		text: 'Si el take profit no dobla el riesgo, la señal se descarta.',
	},
];

/** Recordatorio de por qué el sistema propone (o no) una operación. */
export function TradingRulesStrip() {
	return (
		<section className="flex flex-col gap-4">
			<div className="flex flex-col gap-1">
				<h2 className="text-lg font-semibold tracking-tight">
					Las reglas que nunca se saltan
				</h2>
				<p className="text-sm text-muted-foreground">
					La IA evalúa cada operación, pero solo sale si cumple estas cuatro
					reglas.
				</p>
			</div>
			<ol className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
				{RULES.map((rule, index) => (
					<li
						key={rule.title}
						className="flex animate-in flex-col gap-2 rounded-2xl border bg-card p-4 fade-in slide-in-from-bottom-2 fill-mode-both"
						style={{ animationDelay: `${index * 70}ms` }}
					>
						<span className="flex size-9 items-center justify-center rounded-lg bg-primary/10 text-primary">
							<rule.icon className="size-4.5" />
						</span>
						<span className="text-sm font-semibold">{rule.title}</span>
						<span className="text-sm text-muted-foreground">{rule.text}</span>
					</li>
				))}
			</ol>
		</section>
	);
}
