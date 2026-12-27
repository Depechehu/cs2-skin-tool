from __future__ import annotations

import math

import pytest

from cs2_skin_tool.catalog import Catalog
from cs2_skin_tool.tradeup import TradeUpError, calculate_tradeup


def test_tradeup_expected_value_and_probabilities(small_catalog: Catalog) -> None:
    inputs = [small_catalog.get("a1")] * 7 + [small_catalog.get("b1")] * 3
    result = calculate_tradeup(small_catalog, inputs)

    assert result.rarity == "Mil-Spec"
    assert result.next_rarity == "Restricted"
    assert result.total_cost == pytest.approx(1.60)
    assert result.expected_value == pytest.approx(2.00)
    assert result.expected_profit == pytest.approx(0.40)
    assert result.roi_percent == pytest.approx(25.0)
    assert result.avg_float is None

    outcomes = {o.skin.name: o for o in result.outcomes}
    assert set(outcomes) == {"Alpha Restricted", "Alpha Classified", "Beta Restricted"}
    assert outcomes["Alpha Restricted"].probability == pytest.approx(0.35)
    assert outcomes["Alpha Classified"].probability == pytest.approx(0.35)
    assert outcomes["Beta Restricted"].probability == pytest.approx(0.30)
    assert outcomes["Alpha Restricted"].collection_probability == pytest.approx(0.70)
    assert outcomes["Beta Restricted"].collection_probability == pytest.approx(0.30)
    assert math.fsum(o.probability for o in result.outcomes) == pytest.approx(1.0)


def test_tradeup_with_floats_and_predicted_float(small_catalog: Catalog) -> None:
    inputs = [small_catalog.get("a1")] * 7 + [small_catalog.get("b1")] * 3
    floats = [0.10] * 7 + [0.30] * 3
    result = calculate_tradeup(small_catalog, inputs, floats=floats)

    assert result.avg_float == pytest.approx(0.16)
    outcomes = {o.skin.name: o for o in result.outcomes}
    # avg_float * (max_float - min_float) + min_float
    assert outcomes["Alpha Restricted"].expected_float == pytest.approx(0.16 * 0.80 + 0.00)
    assert outcomes["Alpha Classified"].expected_float == pytest.approx(0.16 * 0.50 + 0.05)
    assert outcomes["Beta Restricted"].expected_float == pytest.approx(0.16 * 0.90 + 0.10)


def test_tradeup_custom_costs(small_catalog: Catalog) -> None:
    inputs = [small_catalog.get("a1")] * 10
    result = calculate_tradeup(small_catalog, inputs, costs=[1.0] * 10)

    assert result.total_cost == pytest.approx(10.0)
    assert result.expected_value == pytest.approx(2.0)  # 0.5 * (1 + 3)
    assert result.expected_profit == pytest.approx(-8.0)
    assert result.roi_percent == pytest.approx(-80.0)


def test_tradeup_zero_cost_roi_is_none(small_catalog: Catalog) -> None:
    inputs = [small_catalog.get("a1")] * 10
    result = calculate_tradeup(small_catalog, inputs, costs=[0.0] * 10)
    assert result.roi_percent is None
    assert result.expected_profit == pytest.approx(result.expected_value)


def test_tradeup_errors(small_catalog: Catalog) -> None:
    a1 = small_catalog.get("a1")
    b1 = small_catalog.get("b1")
    ar1 = small_catalog.get("ar1")
    ac1 = small_catalog.get("ac1")
    c1 = small_catalog.get("c1")

    with pytest.raises(TradeUpError):
        calculate_tradeup(small_catalog, [a1] * 9)

    with pytest.raises(TradeUpError):
        calculate_tradeup(small_catalog, [a1] * 9 + [ar1])

    with pytest.raises(TradeUpError):
        calculate_tradeup(small_catalog, [ac1] * 10)  # Covert -> нет следующего уровня

    with pytest.raises(TradeUpError):
        calculate_tradeup(small_catalog, [c1] * 10)  # в коллекции C нет Restricted

    with pytest.raises(TradeUpError):
        calculate_tradeup(small_catalog, [a1] * 10, floats=[0.1] * 9)

    with pytest.raises(TradeUpError):
        calculate_tradeup(small_catalog, [a1] * 10, floats=[0.1] * 9 + [1.5])

    with pytest.raises(TradeUpError):
        calculate_tradeup(small_catalog, [a1] * 10, costs=[-1.0] * 10)

    with pytest.raises(TradeUpError):
        calculate_tradeup(small_catalog, [a1] * 9 + [b1], costs=[0.0] * 9)


def test_tradeup_mixed_collections(small_catalog: Catalog) -> None:
    inputs = [small_catalog.get("a1")] * 5 + [small_catalog.get("a2")] * 5
    result = calculate_tradeup(small_catalog, inputs)
    # 5 входов коллекции A и 5 входов той же коллекции A (разные скины) -> 100% коллекции A
    assert result.expected_value == pytest.approx(2.0)
    assert all(o.collection_probability == pytest.approx(1.0) for o in result.outcomes)


def test_tradeup_to_dict(small_catalog: Catalog) -> None:
    inputs = [small_catalog.get("a1")] * 7 + [small_catalog.get("b1")] * 3
    result = calculate_tradeup(small_catalog, inputs, floats=[0.10] * 7 + [0.30] * 3)
    data = result.to_dict()

    assert data["rarity"] == "Mil-Spec"
    assert data["next_rarity"] == "Restricted"
    assert data["total_cost"] == pytest.approx(1.6)
    assert data["expected_value"] == pytest.approx(2.0)
    assert data["expected_profit"] == pytest.approx(0.4)
    assert data["roi_percent"] == pytest.approx(25.0)
    assert data["avg_float"] == pytest.approx(0.16)
    assert len(data["inputs"]) == 10
    assert len(data["outcomes"]) == 3
    assert math.fsum(o["probability"] for o in data["outcomes"]) == pytest.approx(1.0)
    assert data["outcomes"][0]["probability_percent"] == pytest.approx(35.0)


def test_default_catalog_tradeup(default_catalog: Catalog) -> None:
    inputs = [default_catalog.get("phoenix-ak-47-redline")] * 10
    result = calculate_tradeup(default_catalog, inputs)
    assert result.next_rarity == "Covert"
    assert len(result.outcomes) == 1
    assert result.outcomes[0].skin.id == "phoenix-awp-asiimov"
    assert result.outcomes[0].probability == pytest.approx(1.0)
    assert result.expected_value == pytest.approx(58.0)
    assert result.total_cost == pytest.approx(85.0)
    assert result.expected_profit == pytest.approx(-27.0)
    assert result.roi_percent == pytest.approx(-31.7647, abs=1e-3)
