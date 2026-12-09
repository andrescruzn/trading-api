import { useEffect, useRef, useState } from 'react';

/**
 * Ancho actual de un elemento (ResizeObserver). Los gráficos SVG lo usan para
 * dibujar a la medida del contenedor; vale 0 hasta la primera medición.
 */
function useElementWidth<T extends HTMLElement = HTMLDivElement>() {
	const ref = useRef<T>(null);
	const [width, setWidth] = useState(0);
	useEffect(() => {
		const node = ref.current;
		if (!node) return;
		const observer = new ResizeObserver(([entry]) =>
			setWidth(entry.contentRect.width),
		);
		observer.observe(node);
		return () => observer.disconnect();
	}, []);
	return { ref, width };
}

export { useElementWidth };
