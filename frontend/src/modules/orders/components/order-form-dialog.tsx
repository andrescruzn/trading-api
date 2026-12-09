import { zodResolver } from '@hookform/resolvers/zod';
import { IconAlertTriangle, IconLoader2 } from '@tabler/icons-react';
import { useEffect, useState } from 'react';
import { Controller, useForm, useWatch } from 'react-hook-form';
import { z } from 'zod';
import type { Bot } from '@/modules/bots/api/bots.api';
import { useSymbolsQuery } from '@/modules/market/hooks/use-market-queries';
import { isPerpetualSymbol } from '@/modules/market/lib/market-labels';
import type {
	OrderInput,
	OrderSide,
	OrderType,
} from '@/modules/orders/api/orders.api';
import { useCreateOrderMutation } from '@/modules/orders/hooks/use-orders-mutations';
import { useBotPositionsQuery } from '@/modules/orders/hooks/use-orders-queries';
import {
	ORDER_SIDE_LABELS,
	ORDER_SIDE_OPTIONS,
	ORDER_TYPE_LABELS,
	ORDER_TYPE_OPTIONS,
	orderNeedsPrice,
	orderNeedsStopPrice,
} from '@/modules/orders/lib/orders-labels';
import { OptionSelect } from '@/modules/shared/components/option-select';
import {
	formatNumber,
	formatPrice,
	toNumber,
} from '@/modules/shared/lib/format';
import { getErrorMessage } from '@/modules/shared/lib/get-error-message';
import { requiredSelectField } from '@/modules/shared/lib/required-select-field';
import {
	Alert,
	AlertDescription,
	AlertTitle,
} from '@/modules/ui/components/alert';
import {
	AlertDialog,
	AlertDialogAction,
	AlertDialogCancel,
	AlertDialogContent,
	AlertDialogDescription,
	AlertDialogFooter,
	AlertDialogHeader,
	AlertDialogTitle,
} from '@/modules/ui/components/alert-dialog';
import { Button } from '@/modules/ui/components/button';
import {
	Dialog,
	DialogBody,
	DialogContent,
	DialogDescription,
	DialogFooter,
	DialogHeader,
	DialogTitle,
} from '@/modules/ui/components/dialog';
import {
	Field,
	FieldDescription,
	FieldError,
	FieldGroup,
	FieldLabel,
} from '@/modules/ui/components/field';
import { Input } from '@/modules/ui/components/input';
import { toast } from '@/modules/ui/components/toast';

/** Acepta `0,5` además de `0.5`; el backend espera punto decimal. */
function normalizeDecimal(value: string): string {
	return value.trim().replace(',', '.');
}

function isPositiveDecimal(value: string): boolean {
	const normalized = normalizeDecimal(value);
	return normalized !== '' && Number(normalized) > 0;
}

/** Vacío (no se envía) o un número mayor que 0. */
function isEmptyOrPositive(value: string): boolean {
	return value.trim() === '' || isPositiveDecimal(value);
}

/**
 * ¿La orden abre o aumenta la posición? Compra: si no hay un corto abierto.
 * Venta: solo en un perpetuo y sin un largo abierto (abre o aumenta un corto).
 * Misma regla que el backend (`CreateOrderService._intent`).
 */
function opensPosition(
	side: string | null,
	held: number,
	perpetual: boolean,
): boolean {
	if (side === 'buy') return held >= 0;
	if (side === 'sell') return perpetual && held <= 0;
	return false;
}

/** SL/TP automáticos solo en órdenes a mercado que abren posición (lo exige el backend). */
function allowsProtection(type: string | null, opens: boolean): boolean {
	return type === 'market' && opens;
}

const orderSchema = z
	.object({
		side: requiredSelectField('Elige el lado'),
		type: requiredSelectField('Elige el tipo de orden'),
		qty: z
			.string()
			.refine(isPositiveDecimal, 'Escribe una cantidad mayor que 0'),
		price: z.string(),
		stop_price: z.string(),
		stop_loss: z
			.string()
			.refine(isEmptyOrPositive, 'Escribe un número mayor que 0'),
		take_profit: z
			.string()
			.refine(isEmptyOrPositive, 'Escribe un número mayor que 0'),
	})
	.superRefine((values, ctx) => {
		if (orderNeedsPrice(values.type) && !isPositiveDecimal(values.price)) {
			ctx.addIssue({
				code: 'custom',
				path: ['price'],
				message: 'Escribe un precio límite mayor que 0',
			});
		}
		if (
			orderNeedsStopPrice(values.type) &&
			!isPositiveDecimal(values.stop_price)
		) {
			ctx.addIssue({
				code: 'custom',
				path: ['stop_price'],
				message: 'Escribe un precio stop mayor que 0',
			});
		}
	});

type OrderValues = z.output<typeof orderSchema>;

const DEFAULT_VALUES: z.input<typeof orderSchema> = {
	side: 'buy',
	type: 'market',
	qty: '',
	price: '',
	stop_price: '',
	stop_loss: '',
	take_profit: '',
};

type OrderFormDialogProps = {
	open: boolean;
	onOpenChange: (open: boolean) => void;
	/** Bot al que se envía la orden (el elegido en la página). */
	bot: Bot | null;
	/** Ej. `#12 · BTC/USDT · 4h`. */
	botLabel: string;
};

export function OrderFormDialog({
	open,
	onOpenChange,
	bot,
	botLabel,
}: OrderFormDialogProps) {
	const createMutation = useCreateOrderMutation();
	const positionsQuery = useBotPositionsQuery(bot?.id ?? null);
	const symbolsQuery = useSymbolsQuery();
	const held =
		toNumber(
			positionsQuery.data?.find((item) => item.symbol_id === bot?.symbol_id)
				?.qty,
		) ?? 0;
	const perpetual = isPerpetualSymbol(
		symbolsQuery.data?.find((item) => item.id === bot?.symbol_id)?.symbol,
	);
	// Orden live a la espera de confirmación explícita.
	const [pendingLive, setPendingLive] = useState<OrderInput | null>(null);
	const isLive = bot?.mode === 'live';
	const isRunning = bot?.status === 'running';

	const form = useForm<z.input<typeof orderSchema>, unknown, OrderValues>({
		resolver: zodResolver(orderSchema),
		defaultValues: DEFAULT_VALUES,
	});
	const type = useWatch({ control: form.control, name: 'type' });
	const side = useWatch({ control: form.control, name: 'side' });
	const opens = opensPosition(side, held, perpetual);
	const showProtection = allowsProtection(type, opens);

	useEffect(() => {
		if (!open) return;
		form.reset(DEFAULT_VALUES);
		setPendingLive(null);
	}, [open, form]);

	function sendOrder(input: OrderInput) {
		createMutation.mutate(input, {
			onSuccess: () => {
				toast.add({ title: 'Orden ejecutada', type: 'success' });
				setPendingLive(null);
				onOpenChange(false);
			},
			onError: (error) =>
				toast.add({
					title: 'No pudimos ejecutar la orden',
					description: getErrorMessage(error),
					type: 'error',
				}),
		});
	}

	function handleSubmit(values: OrderValues) {
		if (!bot) return;
		const input: OrderInput = {
			bot_id: bot.id,
			side: values.side as OrderSide,
			type: values.type as OrderType,
			qty: normalizeDecimal(values.qty),
			// Solo se envían los precios que pide el tipo: el backend rechaza
			// un precio límite en una orden de mercado.
			...(orderNeedsPrice(values.type) && {
				price: normalizeDecimal(values.price),
			}),
			...(orderNeedsStopPrice(values.type) && {
				stop_price: normalizeDecimal(values.stop_price),
			}),
			...(showProtection &&
				values.stop_loss.trim() && {
					stop_loss: normalizeDecimal(values.stop_loss),
				}),
			...(showProtection &&
				values.take_profit.trim() && {
					take_profit: normalizeDecimal(values.take_profit),
				}),
		};
		if (isLive) {
			setPendingLive(input);
			return;
		}
		sendOrder(input);
	}

	const priceFields: {
		name: 'price' | 'stop_price';
		label: string;
		placeholder: string;
	}[] = [
		...(orderNeedsPrice(type)
			? [
					{
						name: 'price' as const,
						label: 'Precio límite',
						placeholder: '65000',
					},
				]
			: []),
		...(orderNeedsStopPrice(type)
			? [
					{
						name: 'stop_price' as const,
						label: 'Precio stop',
						placeholder: '64000',
					},
				]
			: []),
	];

	return (
		<Dialog open={open} onOpenChange={onOpenChange}>
			<DialogContent className="sm:max-w-lg">
				<DialogHeader>
					<DialogTitle>Nueva orden</DialogTitle>
					<DialogDescription>
						Bot {botLabel}. La orden se ejecuta al enviarla.
					</DialogDescription>
				</DialogHeader>
				<form
					id="order-form"
					onSubmit={form.handleSubmit(handleSubmit)}
					noValidate
					className="contents"
				>
					<DialogBody>
						<FieldGroup>
							{isLive && (
								<Alert variant="destructive">
									<IconAlertTriangle />
									<AlertTitle>Agente real: dinero real</AlertTitle>
									<AlertDescription>
										Esta orden se envía a Binance con el dinero del fondo. Te
										pediremos confirmarla.
									</AlertDescription>
								</Alert>
							)}
							{bot && !isRunning && (
								<Alert>
									<IconAlertTriangle />
									<AlertTitle>El agente no está activo</AlertTitle>
									<AlertDescription>
										Solo los agentes activos aceptan órdenes. Inícialo desde su
										página.
									</AlertDescription>
								</Alert>
							)}
							<div className="grid gap-4 sm:grid-cols-2">
								<Controller
									name="side"
									control={form.control}
									render={({ field, fieldState }) => (
										<Field data-invalid={fieldState.invalid}>
											<FieldLabel htmlFor="order-side" required>
												Lado
											</FieldLabel>
											<OptionSelect
												id="order-side"
												value={field.value}
												onChange={field.onChange}
												options={ORDER_SIDE_OPTIONS}
												aria-invalid={fieldState.invalid}
											/>
											{fieldState.invalid && (
												<FieldError errors={[fieldState.error]} />
											)}
										</Field>
									)}
								/>
								<Controller
									name="type"
									control={form.control}
									render={({ field, fieldState }) => (
										<Field data-invalid={fieldState.invalid}>
											<FieldLabel htmlFor="order-type" required>
												Tipo
											</FieldLabel>
											<OptionSelect
												id="order-type"
												value={field.value}
												onChange={field.onChange}
												options={ORDER_TYPE_OPTIONS}
												aria-invalid={fieldState.invalid}
											/>
											{fieldState.invalid && (
												<FieldError errors={[fieldState.error]} />
											)}
										</Field>
									)}
								/>
							</div>
							<Controller
								name="qty"
								control={form.control}
								render={({ field, fieldState }) => (
									<Field data-invalid={fieldState.invalid}>
										<FieldLabel htmlFor="order-qty" required>
											Cantidad
										</FieldLabel>
										<Input
											{...field}
											id="order-qty"
											inputMode="decimal"
											placeholder="0.01"
											autoComplete="off"
											aria-invalid={fieldState.invalid}
										/>
										<FieldDescription>
											En unidades del activo base: BTC en BTC/USDT, onzas de oro
											en XAU/USDT:USDT.
										</FieldDescription>
										{fieldState.invalid && (
											<FieldError errors={[fieldState.error]} />
										)}
									</Field>
								)}
							/>
							{priceFields.length > 0 && (
								<div className="grid gap-4 sm:grid-cols-2">
									{priceFields.map((item) => (
										<Controller
											key={item.name}
											name={item.name}
											control={form.control}
											render={({ field, fieldState }) => (
												<Field data-invalid={fieldState.invalid}>
													<FieldLabel htmlFor={`order-${item.name}`} required>
														{item.label}
													</FieldLabel>
													<Input
														{...field}
														id={`order-${item.name}`}
														inputMode="decimal"
														placeholder={item.placeholder}
														autoComplete="off"
														aria-invalid={fieldState.invalid}
													/>
													{fieldState.invalid && (
														<FieldError errors={[fieldState.error]} />
													)}
												</Field>
											)}
										/>
									))}
								</div>
							)}
							{showProtection && (
								<div className="flex flex-col gap-3 rounded-lg border p-3">
									<div>
										<p className="text-sm font-medium">
											Protección automática (opcional)
										</p>
										<p className="text-sm text-muted-foreground">
											{side === 'sell'
												? 'Cierra el corto solo si el precio sube al stop loss o baja al take profit.'
												: 'Cierra la posición sola si el precio baja al stop loss o sube al take profit.'}{' '}
											Con los dos, el take profit debe estar al menos el doble
											de lejos que el stop loss.
										</p>
									</div>
									<div className="grid gap-4 sm:grid-cols-2">
										{(
											[
												{
													name: 'stop_loss',
													label: 'Stop loss',
													placeholder: '62000',
												},
												{
													name: 'take_profit',
													label: 'Take profit',
													placeholder: '71000',
												},
											] as const
										).map((item) => (
											<Controller
												key={item.name}
												name={item.name}
												control={form.control}
												render={({ field, fieldState }) => (
													<Field data-invalid={fieldState.invalid}>
														<FieldLabel htmlFor={`order-${item.name}`}>
															{item.label}
														</FieldLabel>
														<Input
															{...field}
															id={`order-${item.name}`}
															inputMode="decimal"
															placeholder={item.placeholder}
															autoComplete="off"
															aria-invalid={fieldState.invalid}
														/>
														{fieldState.invalid && (
															<FieldError errors={[fieldState.error]} />
														)}
													</Field>
												)}
											/>
										))}
									</div>
									{isLive && (
										<p className="text-sm text-muted-foreground">
											En los agentes reales, el stop loss queda como orden en
											Binance.
										</p>
									)}
								</div>
							)}
						</FieldGroup>
					</DialogBody>
				</form>
				<DialogFooter>
					<Button variant="outline" onClick={() => onOpenChange(false)}>
						Cancelar
					</Button>
					<Button
						type="submit"
						form="order-form"
						variant={isLive ? 'destructive' : 'default'}
						disabled={!bot || !isRunning || createMutation.isPending}
					>
						{createMutation.isPending && (
							<IconLoader2 className="animate-spin" />
						)}
						Ejecutar orden
					</Button>
				</DialogFooter>

				{/* Dentro del diálogo para que Base UI lo trate como diálogo anidado. */}
				<AlertDialog
					open={!!pendingLive}
					onOpenChange={(next) => !next && setPendingLive(null)}
				>
					<AlertDialogContent>
						<AlertDialogHeader>
							<AlertDialogTitle>
								¿Ejecutar la orden con dinero real?
							</AlertDialogTitle>
							<AlertDialogDescription>
								El agente {botLabel} es real: la orden se envía a Binance y no
								se puede deshacer.
							</AlertDialogDescription>
						</AlertDialogHeader>
						{pendingLive && (
							<dl className="grid grid-cols-2 gap-3 text-sm">
								<div>
									<dt className="text-muted-foreground">Lado</dt>
									<dd className="font-medium">
										{ORDER_SIDE_LABELS[pendingLive.side]}
									</dd>
								</div>
								<div>
									<dt className="text-muted-foreground">Tipo</dt>
									<dd className="font-medium">
										{ORDER_TYPE_LABELS[pendingLive.type]}
									</dd>
								</div>
								<div>
									<dt className="text-muted-foreground">Cantidad</dt>
									<dd className="font-mono font-medium">
										{formatNumber(pendingLive.qty)}
									</dd>
								</div>
								{(pendingLive.stop_loss || pendingLive.take_profit) && (
									<div className="col-span-2">
										<dt className="text-muted-foreground">Protección</dt>
										<dd className="font-mono font-medium">
											SL{' '}
											{pendingLive.stop_loss
												? formatPrice(pendingLive.stop_loss)
												: '—'}{' '}
											· TP{' '}
											{pendingLive.take_profit
												? formatPrice(pendingLive.take_profit)
												: '—'}
										</dd>
									</div>
								)}
								<div>
									<dt className="text-muted-foreground">Precio</dt>
									<dd className="font-mono font-medium">
										{pendingLive.price
											? formatPrice(pendingLive.price)
											: pendingLive.stop_price
												? `Stop ${formatPrice(pendingLive.stop_price)}`
												: 'A mercado'}
									</dd>
								</div>
							</dl>
						)}
						<AlertDialogFooter>
							<AlertDialogCancel>Cancelar</AlertDialogCancel>
							<AlertDialogAction
								variant="destructive"
								disabled={createMutation.isPending}
								onClick={() => pendingLive && sendOrder(pendingLive)}
							>
								{createMutation.isPending && (
									<IconLoader2 className="animate-spin" />
								)}
								Ejecutar orden
							</AlertDialogAction>
						</AlertDialogFooter>
					</AlertDialogContent>
				</AlertDialog>
			</DialogContent>
		</Dialog>
	);
}
