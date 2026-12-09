/** Unas 4 marcas "redondas" (1, 2, 2,5, 5 × 10ⁿ) entre min y max. */
function niceTicks(min: number, max: number): number[] {
	const span = max - min || Math.abs(max) || 1;
	const raw = span / 3;
	const magnitude = 10 ** Math.floor(Math.log10(raw));
	const step =
		[1, 2, 2.5, 5, 10].map((m) => m * magnitude).find((s) => s >= raw) ?? raw;
	const start = Math.ceil(min / step) * step;
	const ticks: number[] = [];
	for (let value = start; value <= max + step * 1e-9; value += step)
		ticks.push(value);
	return ticks;
}

/**
 * Dominio con un 5 % de aire arriba y abajo, para que la línea no toque los
 * bordes. Con una serie plana abre un margen mínimo.
 */
function paddedDomain(values: number[]): { min: number; max: number } {
	const rawMin = Math.min(...values);
	const rawMax = Math.max(...values);
	const margin = (rawMax - rawMin) * 0.05 || Math.abs(rawMax) * 0.01 || 1;
	return { min: rawMin - margin, max: rawMax + margin };
}

export { niceTicks, paddedDomain };
