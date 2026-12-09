# -*- coding: utf-8 -*-

# ======================================================================
# app/modules/agent/services/agent/analyze_service.py
#
# PROPÓSITO:
# - Implementar el Prompt Maestro del agente de trading.
#
# FLUJO (4 fases, las 3 primeras en Python determinístico):
#   1. Filtro de Régimen → si el régimen del mercado no coincide con el
#      que pide la estrategia, se rechaza sin llamar al LLM.
#   2. Validación de Reglas → cada regla contra los indicadores de la
#      vela; si UNA falla → rechazado.
#   3. Niveles y R/R → entrada = último cierre; SL/TP por ATR (o banda
#      media) con strategies/domain/trade_levels.py, los MISMOS del
#      backtest; tamaño por la regla del 1 %; R/R >= AGENT_MIN_RR_RATIO.
#      Si no se cumple → rechazado, todavía sin gastar LLM.
#   4. Veto del LLM → recibe la operación ya calculada y las últimas
#      velas, y solo la aprueba o la veta con una razón concreta. Los
#      precios que mande se ignoran.
#
# DIRECCIÓN:
#   La define la estrategia (long | short). Un corto solo se analiza en
#   un perpetuo (`BASE/QUOTE:SETTLE`); en spot → AGENT_SHORT_NEEDS_PERPETUAL.
#
# CÁLCULO DE POSICIÓN (Python, no el LLM):
#   position_size = (capital × risk_pct) / |entry − stop_loss|
#   acotada a capital / entry (sin apalancamiento, 1x).
#
# POR QUÉ EL LLM YA NO PONE LOS NIVELES:
#   Antes los inventaba sin saber el R/R mínimo, la distancia máxima ni la
#   dirección, y el backtest medía otros niveles (ATR): un backtest bueno
#   no decía nada del agente. Ahora ambos operan igual.
# ======================================================================

from __future__ import annotations

import json
import logging
import math
from datetime import datetime
from decimal import Decimal
from typing import Any

from app.common.contracts import ServiceResult
from app.modules.agent.domain.analysis_result import AnalysisResult, RuleCheckDetail
from app.modules.agent.llm.llm_client import LLMCallError, LLMClient, LLMParseError
from app.modules.features.domain.indicator_catalog import missing_for_rules
from app.modules.market.domain.ccxt_exchanges import is_perpetual
from app.modules.strategies.domain.rule_evaluation import evaluate_rule
from app.modules.strategies.domain.trade_levels import (
    TradeLevels,
    compute_levels,
    level_feature_keys,
)

logger = logging.getLogger(__name__)

# ------------------------------------------------------------------
# Prompt Maestro por defecto (usado si AGENT_MASTER_PROMPT está vacío)
# ------------------------------------------------------------------
_DEFAULT_SYSTEM_PROMPT = """You are the risk manager of a rules-based trading system.

A deterministic engine has ALREADY checked that this trade matches the required market regime and passes every strategy rule, and has ALREADY computed the entry, stop loss, take profit (risk/reward of at least 2:1) and the position size (1% risk). You do NOT set prices.

Your only job is to VETO the trade when there is a concrete, observable red flag in the data. Approve by default.

Reject (REJECTED) only if at least one of these is clearly visible:
1. Exhaustion against the trade: one of the last 3 candles is a large candle (range above 1.5 ATR) moving against the trade direction and closing near its extreme.
2. No room to the target: for a LONG the price is within 0.5 ATR of the 20-candle high; for a SHORT it is within 0.5 ATR of the 20-candle low.
3. A clear RSI divergence against the trade direction across the recent candles.
4. Abnormal volume against the trade: relative volume above 3x on a recent candle that moved against the trade.
5. The stop loss sits inside normal noise: most recent candle ranges are larger than the distance from entry to stop loss.

Do NOT reject because indicators look mixed, the trend looks mature, or out of generic caution: uncertainty is already handled by the stop loss and the 1% risk rule.

Respond ONLY with valid JSON, no markdown:
{
  "decision": "APPROVED" or "REJECTED",
  "reasoning": "<one sentence citing the specific data point behind the decision>",
  "confidence": <float between 0.0 and 1.0>
}"""


# Operadores soportados en las reglas de la estrategia


# Regla del 1 %: nunca arriesgar más del 1 % del capital por operación
_MAX_RISK_PCT = 0.01

# Velas recientes que se le muestran al LLM (contexto para su veto)
_RECENT_CANDLES = 20


def _effective_risk_pct(value: object) -> float:
    """risk_pct pedido (bot o estrategia) acotado a (0, 1 %]; inválido → 1 %."""
    try:
        pct = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return _MAX_RISK_PCT
    if not math.isfinite(pct) or pct <= 0:
        return _MAX_RISK_PCT
    return min(pct, _MAX_RISK_PCT)


def _positive_price(value: object) -> float | None:
    """Número finito y > 0, o None (el LLM puede devolver texto, null, NaN…)."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) and number > 0 else None


def _confidence(value: object) -> float | None:
    """Confianza del LLM acotada a [0, 1]; fuera de rango o inválida → None."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) and 0.0 <= number <= 1.0 else None


def _reject_json_constant(name: str) -> None:
    """json.loads acepta NaN/Infinity por defecto; aquí se rechazan."""
    raise ValueError(f"Valor no permitido en la respuesta del LLM: {name}")


class AnalyzeService:
    """
    Servicio principal del agente de trading (Prompt Maestro).

    Recibe las IDs de símbolo, timeframe, estrategia, cuenta y feature_set.
    Carga todos los datos necesarios, aplica los 4 filtros y retorna
    un AnalysisResult con la decisión completa.

    Dependencias externas (borrowing de otros módulos):
    - StrategyRepository    : cargar la estrategia con sus reglas
    - AccountRepository     : cargar la cuenta (mode, base_currency)
    - AccountBalanceRepository: capital disponible (free balance)
    - CandleFeatureRepository: indicadores técnicos del último candle
    - CandleRepository      : precio actual (close del último candle)
    - SymbolRepository      : nombre del símbolo para el prompt
    - TimeframeRepository   : nombre del timeframe para el prompt
    - LLMClient             : provider de inteligencia artificial
    """

    def __init__(
        self,
        strategy_repo,
        account_repo,
        balance_repo,
        candle_feature_repo,
        candle_repo,
        symbol_repo,
        timeframe_repo,
        llm_client: LLMClient,
        min_rr_ratio: float,
        master_prompt: str,
    ):
        self._strategy_repo = strategy_repo
        self._account_repo = account_repo
        self._balance_repo = balance_repo
        self._candle_feature_repo = candle_feature_repo
        self._candle_repo = candle_repo
        self._symbol_repo = symbol_repo
        self._timeframe_repo = timeframe_repo
        self._llm = llm_client
        self._min_rr_ratio = min_rr_ratio
        self._system_prompt = master_prompt or _DEFAULT_SYSTEM_PROMPT

    # ==================================================================
    # Punto de entrada público
    # ==================================================================

    def analyze(
        self,
        symbol_id: int,
        timeframe_id: int,
        strategy_id: int,
        account_id: int,
        feature_set_id: int,
        owner_id: int | None = None,
        risk_pct: float | None = None,
        as_of: datetime | None = None,
        capital: Decimal | None = None,
    ) -> ServiceResult[AnalysisResult]:
        """
        Ejecuta el Prompt Maestro completo.

        Args:
            owner_id: si viene, la cuenta debe ser de ese usuario (None = admin).
            risk_pct: riesgo por operación del bot; si no viene se usa el de la
                      estrategia. En ambos casos se acota a la Regla del 1 %.
            as_of:    analiza la vela con ese ts (o la anterior) en vez de la
                      última. El scheduler pasa la última vela CERRADA para no
                      decidir con la vela en formación.
            capital:  capital del agente en el fondo común (M11). Si viene, la
                      regla del 1 % usa este monto y no el saldo libre de la
                      cuenta (que es de todos los participantes).

        Returns:
            ServiceResult[AnalysisResult] con la decisión final y todos
            los detalles intermedios de cada fase.
        """

        # ----------------------------------------------------------
        # Paso 0: Cargar datos desde repositorios
        # ----------------------------------------------------------
        strategy = self._strategy_repo.get_by_id(strategy_id)
        if strategy is None:
            return ServiceResult.fail(
                code="AGENT_STRATEGY_NOT_FOUND", http_status=404
            )

        account = self._account_repo.get_by_id(account_id)
        # Una cuenta ajena se trata como inexistente (no revela su saldo)
        if account is None or (owner_id is not None and account.user_id != owner_id):
            return ServiceResult.fail(
                code="AGENT_ACCOUNT_NOT_FOUND", http_status=404
            )

        effective_risk_pct = _effective_risk_pct(
            risk_pct if risk_pct is not None else strategy.parameters.get("risk_pct")
        )

        symbol = self._symbol_repo.get_by_id(symbol_id)
        if symbol is None:
            return ServiceResult.fail(
                code="AGENT_SYMBOL_NOT_FOUND", http_status=404
            )

        timeframe = self._timeframe_repo.get_by_id(timeframe_id)
        if timeframe is None:
            return ServiceResult.fail(
                code="AGENT_TIMEFRAME_NOT_FOUND", http_status=404
            )

        # Un corto solo existe en perpetuos (en spot no se vende lo que no se tiene)
        direction = strategy.direction
        if direction == "short" and not is_perpetual(symbol.symbol):
            return ServiceResult.fail(
                code="AGENT_SHORT_NEEDS_PERPETUAL", http_status=422
            )

        # Últimas velas (de la más nueva a la más vieja) → precio actual y
        # contexto para el LLM
        candles = self._candle_repo.list_candles(
            symbol_id=symbol_id,
            timeframe_id=timeframe_id,
            to_ts=as_of,
            limit=_RECENT_CANDLES,
        )
        if not candles:
            return ServiceResult.fail(
                code="AGENT_NO_CANDLE_DATA", http_status=422
            )
        current_price = float(candles[0].close)

        # Features técnicos del último candle
        features_list = self._candle_feature_repo.list_features(
            symbol_id=symbol_id,
            timeframe_id=timeframe_id,
            feature_set_id=feature_set_id,
            to_ts=as_of,
            limit=1,
        )
        if not features_list:
            return ServiceResult.fail(
                code="AGENT_NO_FEATURES", http_status=422
            )
        features: dict = features_list[0].features

        # El conjunto de indicadores debe cubrir lo que piden las reglas;
        # si no, cada regla sin dato se rechazaría en silencio.
        # (también los que necesitan el SL/TP: ATR y, si aplica, banda media)
        missing = missing_for_rules(strategy.rules, set(features)) | (
            level_feature_keys(strategy.parameters) - set(features)
        )
        if missing:
            return ServiceResult.fail(
                code="AGENT_FEATURE_SET_INCOMPATIBLE",
                http_status=422,
                meta={"missing": sorted(missing)},
            )

        # Capital: el del agente en el fondo común si viene; si no, el saldo
        # libre en la moneda base de la cuenta.
        base_currency = account.base_currency
        if capital is not None:
            if capital <= 0:
                return ServiceResult.fail(code="AGENT_NO_FUND_CAPITAL", http_status=422)
            capital = float(capital)
        else:
            balance = self._balance_repo.get_latest_by_asset(
                account_id=account_id,
                asset=base_currency,
            )
            if balance is None or float(balance.free) <= 0:
                return ServiceResult.fail(
                    code="AGENT_NO_BALANCE", http_status=422
                )
            capital = float(balance.free)

        # ----------------------------------------------------------
        # Fase 1: Filtro de Régimen (Python determinístico)
        # ----------------------------------------------------------
        regime = features.get("regime", "unknown")
        regime_check_passed = self._check_regime(
            required_regime=strategy.regime_required,
            current_regime=regime,
        )

        if not regime_check_passed:
            return ServiceResult.ok(
                data=AnalysisResult(
                    decision="REJECTED",
                    rejection_reason="REGIME_MISMATCH",
                    entry=None,
                    stop_loss=None,
                    take_profit=None,
                    position_size=None,
                    rr_ratio=None,
                    reasoning=(
                        f"Régimen actual '{regime}' no coincide con "
                        f"'{strategy.regime_required}' requerido por la estrategia."
                    ),
                    confidence=None,
                    regime_check_passed=False,
                    rules_check_passed=False,
                    rr_check_passed=False,
                    direction=direction,
                    meta=self._build_meta(
                        symbol=symbol, timeframe=timeframe, strategy=strategy,
                        account=account, capital=capital, current_price=current_price,
                        features=features, regime=regime,
                    ),
                )
            )

        # ----------------------------------------------------------
        # Fase 2: Validación de Reglas (Python determinístico)
        # ----------------------------------------------------------
        rules_detail = self._evaluate_rules(
            rules=strategy.rules,
            features=features,
        )
        rules_check_passed = all(r.passed for r in rules_detail)

        if not rules_check_passed:
            failed = [r.indicator for r in rules_detail if not r.passed]
            return ServiceResult.ok(
                data=AnalysisResult(
                    decision="REJECTED",
                    rejection_reason="RULES_NOT_MET",
                    entry=None,
                    stop_loss=None,
                    take_profit=None,
                    position_size=None,
                    rr_ratio=None,
                    reasoning=f"Reglas no cumplidas: {', '.join(failed)}.",
                    confidence=None,
                    regime_check_passed=True,
                    rules_check_passed=False,
                    rr_check_passed=False,
                    rules_detail=rules_detail,
                    direction=direction,
                    meta=self._build_meta(
                        symbol=symbol, timeframe=timeframe, strategy=strategy,
                        account=account, capital=capital, current_price=current_price,
                        features=features, regime=regime,
                    ),
                )
            )

        meta = self._build_meta(
            symbol=symbol, timeframe=timeframe, strategy=strategy,
            account=account, capital=capital, current_price=current_price,
            features=features, regime=regime,
        )

        def _result(
            decision: str,
            reason: str | None,
            reasoning: str,
            levels: TradeLevels | None = None,
            position_size: float | None = None,
            rr_ratio: float | None = None,
            confidence: float | None = None,
            llm_call: dict | None = None,
        ) -> ServiceResult[AnalysisResult]:
            return ServiceResult.ok(
                data=AnalysisResult(
                    decision=decision,
                    rejection_reason=reason,
                    entry=float(levels.entry) if levels else None,
                    stop_loss=float(levels.stop_loss) if levels else None,
                    take_profit=float(levels.take_profit) if levels else None,
                    position_size=position_size,
                    rr_ratio=rr_ratio,
                    reasoning=reasoning,
                    confidence=confidence,
                    regime_check_passed=True,
                    rules_check_passed=True,
                    rr_check_passed=rr_ratio is not None and rr_ratio >= self._min_rr_ratio,
                    rules_detail=rules_detail,
                    meta=meta,
                    direction=direction,
                    **(llm_call or {}),
                )
            )

        # ----------------------------------------------------------
        # Fase 3: Niveles, tamaño y R/R (Python, Decimal)
        # Entrada = último cierre; SL/TP con la misma función del backtest
        # ----------------------------------------------------------
        levels = compute_levels(
            direction, Decimal(str(current_price)), features, strategy.parameters
        )
        if levels is None:
            return _result(
                "REJECTED",
                "LEVELS_UNAVAILABLE",
                "No se pudieron calcular el stop loss y el take profit: falta el ATR "
                "o la banda media no deja recorrido en la dirección de la operación.",
            )

        d_capital = Decimal(str(capital))
        size = d_capital * Decimal(str(effective_risk_pct)) / levels.risk_per_unit
        # Sin apalancamiento (spot y perpetuos a 1x): la posición nunca vale
        # más que el capital. Con un stop muy cerca de la entrada la regla del
        # 1 % pediría más; se recorta y el riesgo real queda por debajo del 1 %.
        size = min(size, d_capital / levels.entry)
        position_size = round(float(size), 8)
        rr_ratio = round(float(levels.rr_ratio), 4)

        if rr_ratio < self._min_rr_ratio:
            return _result(
                "REJECTED",
                "RR_RATIO_TOO_LOW",
                f"R/R {rr_ratio:.2f} es menor al mínimo requerido de {self._min_rr_ratio:.1f}.",
                levels=levels, position_size=position_size, rr_ratio=rr_ratio,
            )

        # ----------------------------------------------------------
        # Fase 4: Veto del LLM (aprueba o rechaza la operación calculada)
        # ----------------------------------------------------------
        user_message = self._build_user_message(
            symbol=symbol,
            timeframe=timeframe,
            strategy=strategy,
            current_price=current_price,
            capital=capital,
            base_currency=base_currency,
            regime=regime,
            features=features,
            rules_detail=rules_detail,
            risk_pct=effective_risk_pct,
            levels=levels,
            position_size=position_size,
            rr_ratio=rr_ratio,
            candles=candles,
        )

        try:
            completion = self._llm.complete(
                system_prompt=self._system_prompt,
                user_message=user_message,
            )
        except LLMCallError as exc:
            logger.error("LLM call failed: %s", exc)
            return ServiceResult.fail(
                code="AGENT_LLM_CALL_FAILED",
                http_status=502,
                meta={"detail": str(exc)},
            )

        raw_response = completion.text
        # Qué servicio/modelo respondió y cuánto tardó
        llm_call = {
            "llm_provider": completion.provider,
            "llm_model": completion.model,
            "llm_latency_ms": completion.latency_ms,
            "llm_failed_providers": completion.failed_providers,
        }

        try:
            llm_data = self._parse_llm_response(raw_response)
        except LLMParseError as exc:
            logger.error("LLM parse error (%s): %s", completion.provider, exc)
            return ServiceResult.fail(
                code="AGENT_LLM_PARSE_ERROR",
                http_status=502,
                meta={"raw": raw_response[:500], **llm_call},
            )

        reasoning = str(llm_data.get("reasoning", ""))[:1000]
        confidence = _confidence(llm_data.get("confidence"))

        if llm_data.get("decision") != "APPROVED":
            return _result(
                "REJECTED", "LLM_REJECTED", reasoning,
                levels=levels, position_size=position_size, rr_ratio=rr_ratio,
                confidence=confidence, llm_call=llm_call,
            )

        # ¡Operación APROBADA! — pasó las 4 fases
        return _result(
            "APPROVED", None, reasoning,
            levels=levels, position_size=position_size, rr_ratio=rr_ratio,
            confidence=confidence, llm_call=llm_call,
        )

    # ==================================================================
    # Helpers privados
    # ==================================================================

    @staticmethod
    def _check_regime(required_regime: str | None, current_regime: str) -> bool:
        """
        Fase 1: Verifica que el régimen del mercado sea el esperado.
        Si regime_required es None, la estrategia funciona en cualquier régimen.
        """
        if required_regime is None:
            return True
        return current_regime == required_regime

    @staticmethod
    def _evaluate_rules(rules: list[dict], features: dict) -> list[RuleCheckDetail]:
        """
        Fase 2: Evalúa cada regla de la estrategia contra los features actuales.

        Formato de regla:
            {"indicator": "rsi_14", "operator": "lt", "value": 30}

        El campo "value" puede ser:
        - Un número: comparar directamente (rsi_14 < 30)
        - Un string de otro indicator: comparar contra ese valor (ema_20 > ema_50)
        """
        details: list[RuleCheckDetail] = []
        for rule in rules:
            passed, actual = evaluate_rule(rule, features)
            details.append(
                RuleCheckDetail(
                    indicator=rule.get("indicator", ""),
                    operator=rule.get("operator", ""),
                    threshold=rule.get("value"),
                    actual_value=actual,
                    passed=passed,
                )
            )

        return details

    @staticmethod
    def _parse_llm_response(raw: str) -> dict:
        """
        Parsea la respuesta JSON del LLM.

        Limpia bloques de markdown (```json ... ```) antes de parsear.

        Raises:
            LLMParseError: si el JSON es inválido o faltan campos requeridos.
        """
        cleaned = raw.strip()

        # Remover bloques de código markdown si los hay
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            # Quitar la primera línea (```json o ```) y la última (```)
            cleaned = "\n".join(lines[1:-1]) if len(lines) > 2 else cleaned

        try:
            data = json.loads(cleaned, parse_constant=_reject_json_constant)
        except (json.JSONDecodeError, ValueError) as exc:
            raise LLMParseError(raw_response=raw, detail=str(exc)) from exc

        if not isinstance(data, dict):
            raise LLMParseError(
                raw_response=raw,
                detail="La respuesta del LLM no es un objeto JSON.",
            )

        # Validar campo mínimo requerido
        if "decision" not in data:
            raise LLMParseError(
                raw_response=raw,
                detail="Campo 'decision' faltante en respuesta del LLM.",
            )

        return data

    @staticmethod
    def _build_user_message(
        symbol,
        timeframe,
        strategy,
        current_price: float,
        capital: float,
        base_currency: str,
        regime: str,
        features: dict,
        rules_detail: list[RuleCheckDetail],
        risk_pct: float,
        levels: TradeLevels,
        position_size: float,
        rr_ratio: float,
        candles: list,
    ) -> str:
        """Mensaje para el LLM: la operación ya calculada y el contexto reciente."""

        def _fmt(val, decimals: int = 2) -> str:
            if val is None:
                return "N/A"
            try:
                return f"{float(val):.{decimals}f}"
            except (TypeError, ValueError):
                return str(val)

        rules_text = "\n".join(
            f"  - {r.indicator} {r.operator} {r.threshold} [actual={_fmt(r.actual_value, 4)}]"
            for r in rules_detail
        )

        # Solo los indicadores que calcula el conjunto del bot
        indicator_lines: list[tuple[str, str]] = [
            ("rsi_14", f"RSI(14):      {_fmt(features.get('rsi_14'), 2)}"),
            ("ema_20", f"EMA(20):      {_fmt(features.get('ema_20'), 6)}"),
            ("ema_50", f"EMA(50):      {_fmt(features.get('ema_50'), 6)}"),
            ("ema_200", f"EMA(200):     {_fmt(features.get('ema_200'), 6)}"),
            ("dist_ema20_atr", f"Close-EMA20:  {_fmt(features.get('dist_ema20_atr'), 2)} ATR"),
            ("macd", (
                f"MACD:         {_fmt(features.get('macd'), 6)} | "
                f"Signal: {_fmt(features.get('macd_signal'), 6)} | "
                f"Hist: {_fmt(features.get('macd_hist'), 6)}"
            )),
            ("atr_14", f"ATR(14):      {_fmt(features.get('atr_14'), 6)}"),
            ("atr_pct", f"ATR % price:  {_fmt(features.get('atr_pct'), 2)}%"),
            ("bb_upper", (
                f"BB Upper:     {_fmt(features.get('bb_upper'), 6)} | "
                f"Mid: {_fmt(features.get('bb_mid'), 6)} | "
                f"Lower: {_fmt(features.get('bb_lower'), 6)}"
            )),
            ("vol_rel", f"Vol Rel:      {_fmt(features.get('vol_rel'), 2)}x"),
        ]
        indicators_text = "\n".join(
            line for key, line in indicator_lines if key in features
        ) or "  (no indicators)"

        # Velas recientes, de la más vieja a la más nueva
        recent = list(reversed(candles))
        atr = _positive_price(features.get("atr_14"))
        candle_lines = []
        for c in recent:
            o, h, l, cl = float(c.open), float(c.high), float(c.low), float(c.close)
            rng = f"{(h - l) / atr:.2f} ATR" if atr else "N/A"
            candle_lines.append(
                f"  O {o:.8g}  H {h:.8g}  L {l:.8g}  C {cl:.8g}  range {rng}"
                f"  {'up' if cl >= o else 'down'}"
            )
        highs = [float(c.high) for c in recent]
        lows = [float(c.low) for c in recent]
        context_lines = ""
        if highs and atr:
            context_lines = (
                f"{len(recent)}-candle high: {max(highs):.8g} "
                f"({(max(highs) - current_price) / atr:.2f} ATR above price)\n"
                f"{len(recent)}-candle low:  {min(lows):.8g} "
                f"({(current_price - min(lows)) / atr:.2f} ATR below price)\n"
            )

        side = "LONG (buy)" if levels.is_long else "SHORT (sell, perpetual 1x)"
        risk_atr = f"{float(levels.risk_per_unit) / atr:.2f} ATR" if atr else "N/A"
        reward_atr = f"{float(levels.reward_per_unit) / atr:.2f} ATR" if atr else "N/A"

        return (
            f"=== TRADE TO REVIEW ===\n"
            f"SYMBOL: {symbol.symbol}   TIMEFRAME: {timeframe.code}\n"
            f"DIRECTION: {side}\n"
            f"ENTRY (last close): {_fmt(float(levels.entry), 8)}\n"
            f"STOP LOSS:   {_fmt(float(levels.stop_loss), 8)}  (risk {risk_atr})\n"
            f"TAKE PROFIT: {_fmt(float(levels.take_profit), 8)}  (reward {reward_atr})\n"
            f"RISK/REWARD: {rr_ratio:.2f}\n"
            f"POSITION SIZE: {position_size:.8g} units "
            f"(capital {_fmt(capital, 2)} {base_currency}, risk {risk_pct * 100:.1f}%)\n\n"
            f"STRATEGY: {strategy.name} v{strategy.version} "
            f"({strategy.parameters.get('strategy_type', 'N/A')})\n"
            f"REGIME: {regime} (required: {strategy.regime_required or 'any'})\n"
            f"RULES (all passed):\n{rules_text or '  (no rules defined)'}\n\n"
            f"=== INDICATORS (signal candle) ===\n"
            f"{indicators_text}\n\n"
            f"=== RECENT CANDLES (oldest to newest) ===\n"
            f"{context_lines}"
            f"{chr(10).join(candle_lines)}\n\n"
            f"Approve unless one of the red flags is clearly present."
        )

    @staticmethod
    def _build_meta(
        symbol, timeframe, strategy, account, capital, current_price, features, regime
    ) -> dict:
        """Snapshot del contexto para persistir en raw_output / auditoría."""
        return {
            "symbol": symbol.symbol,
            "timeframe": timeframe.code,
            "strategy": strategy.name,
            "strategy_version": strategy.version,
            "direction": strategy.direction,
            "account_mode": account.mode,
            "capital": capital,
            "base_currency": account.base_currency,
            "current_price": current_price,
            "regime": regime,
            "features_snapshot": {
                k: features.get(k)
                for k in (
                    "rsi_14", "ema_20", "ema_50", "ema_200", "dist_ema20_atr",
                    "macd", "atr_14", "atr_pct", "bb_mid", "bb_bandwidth",
                    "vol_rel", "regime",
                )
                if k in features
            },
        }
