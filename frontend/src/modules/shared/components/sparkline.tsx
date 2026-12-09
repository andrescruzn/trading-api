import { useId } from 'react';
import { paddedDomain } from '@/modules/shared/lib/chart-scale';
import { cn } from '@/modules/ui/lib/utils';

type SparklineTone = 'up' | 'down' | 'neutral';

type SparklineProps = {
	/** En orden cronológico. Con menos de 2 puntos no dibuja nada. */
	values: number[];
	/** Alza en verde, baja en rojo, neutro en el color de texto apagado. */
	tone?: SparklineTone;
	/** Línea punteada en 0 cuando la serie lo cruza (p. ej. retornos %). */
	showZero?: boolean;
	className?: string;
};

const VIEW_W = 120;
const VIEW_H = 36;
const PAD_Y = 3;

const STROKE: Record<SparklineTone, string> = {
	up: 'stroke-chart-1',
	down: 'stroke-destructive',
	neutral: 'stroke-muted-foreground',
};

const FILL: Record<SparklineTone, string> = {
	up: 'text-chart-1',
	down: 'text-destructive',
	neutral: 'text-muted-foreground',
};

/**
 * Mini gráfico de tendencia, sin ejes: acompaña a un número que ya dice el
 * valor (por eso es decorativo, `aria-hidden`). Se estira al ancho del
 * contenedor; el trazo no se deforma.
 */
export function Sparkline({
	values,
	tone = 'neutral',
	showZero = false,
	className,
}: SparklineProps) {
	const gradientId = useId();
	if (values.length < 2) return null;

	const { min, max } = paddedDomain(showZero ? [...values, 0] : values);
	const x = (i: number) => (i / (values.length - 1)) * VIEW_W;
	const y = (value: number) =>
		PAD_Y + (1 - (value - min) / (max - min)) * (VIEW_H - PAD_Y * 2);

	const line = values
		.map((value, i) => `${i === 0 ? 'M' : 'L'}${x(i)},${y(value)}`)
		.join(' ');
	const area = `${line} L${VIEW_W},${VIEW_H} L0,${VIEW_H} Z`;

	return (
		<svg
			viewBox={`0 0 ${VIEW_W} ${VIEW_H}`}
			preserveAspectRatio="none"
			aria-hidden
			className={cn('h-9 w-full overflow-visible', FILL[tone], className)}
		>
			<defs>
				<linearGradient id={gradientId} x1="0" x2="0" y1="0" y2="1">
					<stop offset="0%" stopColor="currentColor" stopOpacity={0.22} />
					<stop offset="100%" stopColor="currentColor" stopOpacity={0} />
				</linearGradient>
			</defs>
			{showZero && min < 0 && max > 0 && (
				<line
					x1={0}
					x2={VIEW_W}
					y1={y(0)}
					y2={y(0)}
					className="stroke-border"
					strokeDasharray="3 3"
					vectorEffect="non-scaling-stroke"
				/>
			)}
			<path d={area} fill={`url(#${gradientId})`} />
			<path
				d={line}
				fill="none"
				className={STROKE[tone]}
				strokeWidth={2}
				strokeLinejoin="round"
				strokeLinecap="round"
				vectorEffect="non-scaling-stroke"
			/>
		</svg>
	);
}
