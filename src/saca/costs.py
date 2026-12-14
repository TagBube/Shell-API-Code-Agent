"""Session budget and cost tracking (client-side estimates). Milestone 4.

total_cost_usd from ResultMessage is cumulative per SDK client in streaming mode: we always take
the latest value and never add turn values up. When the SDK client is restarted (/clear, budget
change) the finished segment is carried over, so the budget covers the whole program run.
The hard limit is the workspace spend limit in the Console, not this tracker.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .config import BUDGET_WARN_FRACTION, DEFAULT_BUDGET_USD
from .i18n import tr


@dataclass(frozen=True)
class ModelUsageRow:
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    cost_usd: float = 0.0

    def plus(self, other: ModelUsageRow) -> ModelUsageRow:
        return ModelUsageRow(
            self.model,
            self.input_tokens + other.input_tokens,
            self.output_tokens + other.output_tokens,
            self.cache_read_tokens + other.cache_read_tokens,
            self.cache_write_tokens + other.cache_write_tokens,
            self.cost_usd + other.cost_usd,
        )


def usage_rows_from_sdk(model_usage: dict | None) -> tuple[ModelUsageRow, ...]:
    """Convert ResultMessage.model_usage (camelCase keys) into rows."""
    rows = []
    for model, usage in (model_usage or {}).items():
        rows.append(
            ModelUsageRow(
                model=model,
                input_tokens=int(usage.get("inputTokens", 0) or 0),
                output_tokens=int(usage.get("outputTokens", 0) or 0),
                cache_read_tokens=int(usage.get("cacheReadInputTokens", 0) or 0),
                cache_write_tokens=int(usage.get("cacheCreationInputTokens", 0) or 0),
                cost_usd=float(usage.get("costUSD", 0.0) or 0.0),
            )
        )
    return tuple(rows)


class CostTracker:
    def __init__(
        self,
        limit_usd: float = DEFAULT_BUDGET_USD,
        warn_fraction: float = BUDGET_WARN_FRACTION,
    ) -> None:
        self.limit_usd = limit_usd
        self.warn_fraction = warn_fraction
        self._carried = 0.0
        self._segment = 0.0
        self._carried_models: dict[str, ModelUsageRow] = {}
        self._segment_models: dict[str, ModelUsageRow] = {}
        self._alerted: set[str] = set()

    # ---- numbers
    @property
    def spent(self) -> float:
        return self._carried + self._segment

    @property
    def remaining(self) -> float:
        return max(self.limit_usd - self.spent, 0.0)

    @property
    def fraction(self) -> float:
        return self.spent / self.limit_usd if self.limit_usd > 0 else 1.0

    @property
    def state(self) -> str:
        if self.fraction >= 1.0:
            return "stop"
        return "warn" if self.fraction >= self.warn_fraction else "ok"

    def can_send(self) -> bool:
        return self.fraction < 1.0

    def models(self) -> list[ModelUsageRow]:
        merged = dict(self._carried_models)
        for model, row in self._segment_models.items():
            merged[model] = merged[model].plus(row) if model in merged else row
        return sorted(merged.values(), key=lambda r: r.cost_usd, reverse=True)

    # ---- updates
    def update(self, cumulative_usd: float | None, rows: Iterable[ModelUsageRow] = ()) -> None:
        if cumulative_usd is not None:
            self._segment = cumulative_usd  # cumulative: take the latest value
        rows = list(rows)
        if rows:
            self._segment_models = {r.model: r for r in rows}

    def new_segment(self) -> None:
        """Called when the SDK client restarts: keep what was spent so far."""
        self._carried += self._segment
        self._segment = 0.0
        for model, row in self._segment_models.items():
            self._carried_models[model] = (
                self._carried_models[model].plus(row) if model in self._carried_models else row
            )
        self._segment_models = {}

    def set_limit(self, usd: float) -> None:
        if usd <= 0:
            raise ValueError(
                tr("The budget must be greater than 0.", "Das Budget muss größer als 0 sein.")
            )
        self.limit_usd = usd
        self._alerted = {a for a in self._alerted if self._still_reached(a)}

    def _still_reached(self, alert: str) -> bool:
        return self.state == alert or (alert == "warn" and self.state == "stop")

    def take_alert(self) -> str | None:
        """'warn' at 80 %, 'stop' at 100 %: each is reported once until the limit changes."""
        state = self.state
        if state == "ok" or state in self._alerted:
            return None
        self._alerted.add(state)
        if state == "stop":
            self._alerted.add("warn")
        return state


def format_usd(value: float) -> str:
    return f"${value:.4f}" if value < 1 else f"${value:.2f}"
