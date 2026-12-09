import {
	IconFlask,
	IconInfoCircle,
	IconNetwork,
	IconWallet,
	IconWalletOff,
} from '@tabler/icons-react';
import { Link } from '@tanstack/react-router';
import type { ReactNode } from 'react';
import type { BotMode } from '@/modules/bots/api/bots.api';
import { formatNumber } from '@/modules/shared/lib/format';
import {
	Alert,
	AlertDescription,
	AlertTitle,
} from '@/modules/ui/components/alert';
import {
	Field,
	FieldDescription,
	FieldError,
	FieldLabel,
} from '@/modules/ui/components/field';
import { Input } from '@/modules/ui/components/input';

type MoneyStepProps = {
	/** `live` = agente real · `sandbox` = testnet de Binance · `paper` = agente demo. */
	mode: BotMode;
	/** Moneda de cotización del símbolo elegido. */
	currency: string;
	/** El símbolo es un perpetuo: en real y sandbox opera en Futuros. */
	perpetual?: boolean;
	/** Solo real: por qué la billetera de Binance no está lista (bloquea crear). */
	walletIssue?: string | null;
	/** Sandbox y demo: monto escrito (texto del input). */
	capital?: string;
	onCapitalChange?: (value: string) => void;
	capitalError?: string;
};

function Explainer({
	icon,
	title,
	children,
}: {
	icon: ReactNode;
	title: string;
	children: ReactNode;
}) {
	return (
		<div className="flex gap-3 rounded-xl border bg-muted/30 p-4">
			<span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
				{icon}
			</span>
			<div className="flex flex-col gap-1">
				<p className="font-medium">{title}</p>
				<p className="text-sm text-muted-foreground">{children}</p>
			</div>
		</div>
	);
}

/** Monto propio de un agente sandbox o demo, con lo que arriesga por operación. */
function CapitalField({
	currency,
	capital,
	onCapitalChange,
	capitalError,
}: Pick<
	MoneyStepProps,
	'currency' | 'capital' | 'onCapitalChange' | 'capitalError'
>) {
	const capitalNumber = Number(capital);
	return (
		<Field data-invalid={!!capitalError}>
			<FieldLabel htmlFor="agent-capital" required>
				Monto con el que opera ({currency})
			</FieldLabel>
			<Input
				id="agent-capital"
				type="number"
				inputMode="decimal"
				min="1"
				value={capital}
				aria-invalid={!!capitalError}
				onChange={(event) => onCapitalChange?.(event.target.value)}
				className="sm:max-w-xs"
			/>
			<FieldDescription>
				Con la regla del 1 %, cada operación arriesga como máximo{' '}
				{capitalNumber > 0
					? `${formatNumber(capitalNumber * 0.01)} ${currency}`
					: '—'}
				.
			</FieldDescription>
			{capitalError && <FieldError errors={[{ message: capitalError }]} />}
		</Field>
	);
}

/**
 * Paso 3: con qué dinero opera el agente. Cada tipo tiene su explicación:
 * - real: la billetera de Binance, con lo que se le asigne en su pestaña Fondo;
 * - sandbox: la testnet de Binance, con el monto que se escribe aquí;
 * - demo: dinero simulado, con el monto que se escribe aquí.
 */
export function MoneyStep({
	mode,
	currency,
	perpetual = false,
	walletIssue,
	capital = '',
	onCapitalChange,
	capitalError,
}: MoneyStepProps) {
	if (mode === 'live') {
		return (
			<div className="flex flex-col gap-4">
				<Explainer
					icon={<IconWallet className="size-5" />}
					title="Billetera de Binance"
				>
					Opera con la billetera de Binance de la plataforma. Su capital es el
					dinero que le asignes desde la pestaña Fondo del agente, una vez
					creado: sin dinero asignado no genera señales.
				</Explainer>
				{walletIssue && (
					<Alert variant="destructive">
						<IconWalletOff />
						<AlertTitle>La billetera de Binance no está lista</AlertTitle>
						<AlertDescription>
							{walletIssue} Hasta entonces no puedes crear agentes reales.{' '}
							<Link to="/admin/wallet" className="font-medium underline">
								Ir a Billetera
							</Link>
						</AlertDescription>
					</Alert>
				)}
				<Alert>
					<IconInfoCircle />
					<AlertTitle>Este agente opera con dinero real</AlertTitle>
					<AlertDescription>
						Sus órdenes se envían a Binance. Si quieres probar la estrategia
						primero, crea un agente sandbox o uno demo.
						{perpetual &&
							' Este símbolo es un perpetuo: opera en la billetera de Futuros de Binance, sin apalancamiento (1x), en compra o en venta en corto según la estrategia. Pasa USDT de Spot a Futuros antes de iniciarlo.'}
					</AlertDescription>
				</Alert>
			</div>
		);
	}

	const field = (
		<CapitalField
			currency={currency}
			capital={capital}
			onCapitalChange={onCapitalChange}
			capitalError={capitalError}
		/>
	);

	if (mode === 'sandbox') {
		return (
			<div className="flex flex-col gap-4">
				<Explainer
					icon={<IconNetwork className="size-5" />}
					title="Testnet de Binance"
				>
					Sus órdenes llegan de verdad a la red de pruebas de Binance, con saldo
					ficticio: pruebas el circuito real completo sin dinero real y sin
					tocar el fondo. El monto que escribas es con el que calcula el 1 %.
				</Explainer>
				{field}
				{perpetual && (
					<Alert>
						<IconInfoCircle />
						<AlertTitle>Este símbolo es un perpetuo</AlertTitle>
						<AlertDescription>
							En la testnet, Spot y Futuros usan claves distintas: solo funciona
							si las claves de testnet del servidor son de Futuros.
						</AlertDescription>
					</Alert>
				)}
			</div>
		);
	}

	return (
		<div className="flex flex-col gap-4">
			<Explainer
				icon={<IconFlask className="size-5" />}
				title="Dinero simulado"
			>
				El agente demo no toca Binance, la billetera ni el fondo: opera con el
				monto que escribas y ves cómo le iría a la estrategia.
			</Explainer>
			{field}
		</div>
	);
}
