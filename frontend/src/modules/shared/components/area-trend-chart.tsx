import { useId, useMemo, useState } from 'react';
import { useElementWidth } from '@/modules/shared/hooks/use-element-width';
import { niceTicks, paddedDomain } from '@/modules/shared/lib/chart-scale';
import {
	formatDate,
	formatDateTime,
	toTimestamp,
} from '@/modules/shared/lib/format';
import { cn } from '@/modules/ui/lib/utils';

// Una sola serie: sin leyenda, el título de la tarjeta la nombra. Mismo
// patrón que `PriceLineChart` (cuadrícula recesiva, crosshair con tooltip y
// recorrido con flechas), pero genérico: cualquier `{ ts, value }`.

type TrendPoint = { ts: string | null; value: number };

type AreaTrendChartProps = {
	/** En cualquier orden: se ordenan por fecha. */
	points: TrendPoint[];
	/** Formato del eje Y y del tooltip (p. ej. `formatPrice`). */
	formatValue: (value: number) => string;
	/** Qué se recorre con las flechas, para lectores de pantalla. */
	ariaLabel: string;
	height?: number;
	className?: string;
};

const PAD = { top: 12, right: 76, bottom: 24, left: 4 };

export function AreaTrendChart({
	points,
	formatValue,
	ariaLabel,
	height = 220,
	className,
}: AreaTrendChartProps) {
	const { ref, width } = useElementWidth();
	const [hover, setHover] = useState<number | null>(null);
	const gradientId = useId();

	const sorted = useMemo(
		() =>
			[...points].sort(
				(a, b) => (toTimestamp(a.ts) ?? 0) - (toTimestamp(b.ts) ?? 0),
			),
		[points],
	);

	if (sorted.length < 2) return null;

	const { min, max } = paddedDomain(sorted.map((p) => p.value));
	const plotWidth = Math.max(width - PAD.left - PAD.right, 1);
	const plotHeight = height - PAD.top - PAD.bottom;
	const x = (i: number) => PAD.left + (i / (sorted.length - 1)) * plotWidth;
	const y = (value: number) =>
		PAD.top + (1 - (value - min) / (max - min)) * plotHeight;

	const line = sorted
		.map((p, i) => `${i === 0 ? 'M' : 'L'}${x(i)},${y(p.value)}`)
		.join(' ');
	const area = `${line} L${x(sorted.length - 1)},${PAD.top + plotHeight} L${x(0)},${PAD.top + plotHeight} Z`;
	const ticks = niceTicks(min, max);
	const lastIndex = sorted.length - 1;
	const last = sorted[lastIndex];
	const active = hover !== null ? sorted[hover] : null;

	function clampIndex(index: number) {
		return Math.min(Math.max(index, 0), lastIndex);
	}

	function onPointerMove(event: React.PointerEvent<SVGSVGElement>) {
		const box = event.currentTarget.getBoundingClientRect();
		const ratio = (event.clientX - box.left - PAD.left) / plotWidth;
		setHover(clampIndex(Math.round(ratio * lastIndex)));
	}

	function onKeyDown(event: React.KeyboardEvent<HTMLDivElement>) {
		if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
		event.preventDefault();
		const delta = event.key === 'ArrowLeft' ? -1 : 1;
		setHover((current) => clampIndex((current ?? lastIndex) + delta));
	}

	const shown = active ?? last;

	return (
		<div
			ref={ref}
			role="slider"
			tabIndex={0}
			aria-label={`${ariaLabel} (usa las flechas para recorrerlo)`}
			aria-valuemin={0}
			aria-valuemax={lastIndex}
			aria-valuenow={hover ?? lastIndex}
			aria-valuetext={`${formatDateTime(shown.ts)}: ${formatValue(shown.value)}`}
			onKeyDown={onKeyDown}
			onBlur={() => setHover(null)}
			className={cn(
				'relative w-full rounded-md outline-none focus-visible:ring-2 focus-visible:ring-ring',
				className,
			)}
			style={{ height }}
		>
			{width > 0 && (
				<svg
					width={width}
					height={height}
					aria-hidden
					className="touch-none text-primary"
					onPointerMove={onPointerMove}
					onPointerLeave={() => setHover(null)}
				>
					<defs>
						<linearGradient id={gradientId} x1="0" x2="0" y1="0" y2="1">
							<stop offset="0%" stopColor="currentColor" stopOpacity={0.24} />
							<stop offset="100%" stopColor="currentColor" stopOpacity={0} />
						</linearGradient>
					</defs>

					{ticks.map((tick) => (
						<g key={tick}>
							<line
								x1={PAD.left}
								x2={PAD.left + plotWidth}
								y1={y(tick)}
								y2={y(tick)}
								className="stroke-border"
								strokeWidth={1}
							/>
							<text
								x={PAD.left + plotWidth + 8}
								y={y(tick)}
								dy="0.32em"
								className="fill-muted-foreground text-[11px] tabular-nums"
							>
								{formatValue(tick)}
							</text>
						</g>
					))}

					<path d={area} fill={`url(#${gradientId})`} />
					<path
						d={line}
						fill="none"
						className="stroke-primary"
						strokeWidth={2}
						strokeLinejoin="round"
						strokeLinecap="round"
					/>

					<text
						x={PAD.left}
						y={height - 6}
						className="fill-muted-foreground text-[11px]"
					>
						{formatDate(sorted[0].ts)}
					</text>
					<text
						x={PAD.left + plotWidth}
						y={height - 6}
						textAnchor="end"
						className="fill-muted-foreground text-[11px]"
					>
						{formatDate(last.ts)}
					</text>

					{active && hover !== null ? (
						<g>
							<line
								x1={x(hover)}
								x2={x(hover)}
								y1={PAD.top}
								y2={PAD.top + plotHeight}
								className="stroke-muted-foreground"
								strokeWidth={1}
							/>
							<circle
								cx={x(hover)}
								cy={y(active.value)}
								r={4}
								className="fill-primary stroke-card"
								strokeWidth={2}
							/>
						</g>
					) : (
						<circle
							cx={x(lastIndex)}
							cy={y(last.value)}
							r={4}
							className="fill-primary stroke-card"
							strokeWidth={2}
						/>
					)}
				</svg>
			)}

			{active && hover !== null && (
				<div
					className="pointer-events-none absolute top-2 rounded-md border bg-popover px-2.5 py-1.5 text-xs text-popover-foreground shadow-sm"
					style={
						x(hover) > width / 2
							? { right: width - x(hover) + 12 }
							: { left: x(hover) + 12 }
					}
				>
					<p className="font-mono text-sm font-semibold tabular-nums">
						{formatValue(active.value)}
					</p>
					<p className="text-muted-foreground">{formatDateTime(active.ts)}</p>
				</div>
			)}
		</div>
	);
}
