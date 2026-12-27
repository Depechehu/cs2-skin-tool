"""Калькулятор трейд-ап контрактов CS2.

Правила расчёта (соответствуют механике трейд-апа CS2/CS:GO):

* В контракт входят ровно 10 скинов одной редкости.
* Результат — один скин следующей редкости той же коллекции, что и один
  случайно выбранный входной скин; каждый вход имеет шанс 1/10.
* Если в коллекции несколько скинов следующей редкости, между ними поровну
  делится вероятность, приходящаяся на эту коллекцию.
* Ожидаемая стоимость — сумма произведений вероятностей исходов на их цены.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Sequence

from .catalog import Catalog, NEXT_RARITY, Skin

TRADE_UP_SIZE = 10


class TradeUpError(ValueError):
    """Ошибка расчёта трейд-ап контракта."""


@dataclass(frozen=True)
class TradeUpOutcome:
    """Один возможный результат контракта."""

    skin: Skin
    collection_probability: float
    probability: float
    expected_float: float | None = None


@dataclass
class TradeUpResult:
    """Итог расчёта трейд-ап контракта."""

    inputs: list[Skin]
    input_floats: list[float | None]
    input_costs: list[float]
    rarity: str
    next_rarity: str
    total_cost: float
    expected_value: float
    expected_profit: float
    roi_percent: float | None
    avg_float: float | None
    outcomes: list[TradeUpOutcome] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "rarity": self.rarity,
            "next_rarity": self.next_rarity,
            "inputs": [
                {
                    "id": skin.id,
                    "full_name": skin.full_name,
                    "collection": skin.collection,
                    "price_usd": skin.price_usd,
                    "cost_usd": cost,
                    "float": fl,
                }
                for skin, cost, fl in zip(self.inputs, self.input_costs, self.input_floats)
            ],
            "total_cost": round(self.total_cost, 4),
            "expected_value": round(self.expected_value, 4),
            "expected_profit": round(self.expected_profit, 4),
            "roi_percent": None if self.roi_percent is None else round(self.roi_percent, 2),
            "avg_float": None if self.avg_float is None else round(self.avg_float, 6),
            "outcomes": [
                {
                    "skin_id": outcome.skin.id,
                    "full_name": outcome.skin.full_name,
                    "collection": outcome.skin.collection,
                    "rarity": outcome.skin.rarity,
                    "price_usd": outcome.skin.price_usd,
                    "probability": round(outcome.probability, 6),
                    "probability_percent": round(outcome.probability * 100, 2),
                    "collection_probability": round(outcome.collection_probability, 6),
                    "expected_float": None
                    if outcome.expected_float is None
                    else round(outcome.expected_float, 6),
                }
                for outcome in self.outcomes
            ],
        }


def _validate_float(value: float, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise TradeUpError(f"{label}: ожидалось число, получено {value!r}")
    if not 0.0 <= value <= 1.0:
        raise TradeUpError(f"{label} должен быть в диапазоне 0..1, получено {value}")
    return float(value)


def calculate_tradeup(
    catalog: Catalog,
    inputs: Sequence[Skin],
    floats: Sequence[float] | None = None,
    costs: Sequence[float] | None = None,
) -> TradeUpResult:
    """Рассчитывает ожидаемую стоимость и распределение исходов контракта."""
    inputs = list(inputs)
    if len(inputs) != TRADE_UP_SIZE:
        raise TradeUpError(f"Для трейд-апа нужно ровно {TRADE_UP_SIZE} скинов, передано: {len(inputs)}")

    rarities = {skin.rarity for skin in inputs}
    if len(rarities) != 1:
        raise TradeUpError("Все 10 скинов должны быть одной редкости: " + ", ".join(sorted(rarities)))
    rarity = next(iter(rarities))
    next_rarity = NEXT_RARITY.get(rarity)
    if next_rarity is None:
        raise TradeUpError(f"Для редкости «{rarity}» нет следующего уровня — трейд-ап невозможен")

    input_floats: list[float | None]
    avg_float: float | None
    if floats is None:
        input_floats = [None] * TRADE_UP_SIZE
        avg_float = None
    else:
        if len(floats) != TRADE_UP_SIZE:
            raise TradeUpError(f"Число значений --float должно быть {TRADE_UP_SIZE} или параметр не задан")
        input_floats = [_validate_float(f, "Износ") for f in floats]
        avg_float = sum(input_floats) / TRADE_UP_SIZE

    if costs is None:
        input_costs = [skin.price_usd for skin in inputs]
    else:
        if len(costs) != TRADE_UP_SIZE:
            raise TradeUpError(f"Число значений --cost должно быть {TRADE_UP_SIZE} или параметр не задан")
        input_costs = []
        for c in costs:
            if isinstance(c, bool) or not isinstance(c, (int, float)) or not math.isfinite(c) or c < 0:
                raise TradeUpError(f"Цена покупки должна быть неотрицательным числом, получено {c!r}")
            input_costs.append(float(c))

    collection_counts: dict[str, int] = {}
    for skin in inputs:
        collection_counts[skin.collection] = collection_counts.get(skin.collection, 0) + 1

    outcomes: list[TradeUpOutcome] = []
    expected_value = 0.0
    for collection, count in collection_counts.items():
        targets = catalog.by_collection_rarity(collection, next_rarity)
        if not targets:
            raise TradeUpError(
                f"В коллекции «{collection}» нет скинов редкости «{next_rarity}» — трейд-ап из неё невозможен"
            )
        collection_probability = count / TRADE_UP_SIZE
        per_skin_probability = collection_probability / len(targets)
        avg_target_price = sum(t.price_usd for t in targets) / len(targets)
        expected_value += collection_probability * avg_target_price
        for target in targets:
            expected_float = None
            if avg_float is not None:
                expected_float = avg_float * (target.max_float - target.min_float) + target.min_float
            outcomes.append(
                TradeUpOutcome(
                    skin=target,
                    collection_probability=collection_probability,
                    probability=per_skin_probability,
                    expected_float=expected_float,
                )
            )

    outcomes.sort(key=lambda o: (-o.probability, o.skin.full_name.casefold(), o.skin.collection.casefold()))
    total_cost = sum(input_costs)
    expected_profit = expected_value - total_cost
    roi_percent = (expected_profit / total_cost * 100.0) if total_cost > 0 else None

    return TradeUpResult(
        inputs=inputs,
        input_floats=input_floats,
        input_costs=input_costs,
        rarity=rarity,
        next_rarity=next_rarity,
        total_cost=total_cost,
        expected_value=expected_value,
        expected_profit=expected_profit,
        roi_percent=roi_percent,
        avg_float=avg_float,
        outcomes=outcomes,
    )
