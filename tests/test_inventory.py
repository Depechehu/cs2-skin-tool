from __future__ import annotations

import json
from pathlib import Path

import pytest

from cs2_skin_tool.catalog import Catalog, CatalogError
from cs2_skin_tool.inventory import Inventory, InventoryError, default_inventory_path


def test_add_default_price_and_summary(small_catalog: Catalog, tmp_path: Path) -> None:
    inv = Inventory.load(tmp_path / "inv.json", small_catalog)
    entry = inv.add("a1", qty=3)
    assert entry.quantity == 3
    assert entry.buy_price == pytest.approx(0.10)
    assert entry.skin_id == "a1"

    inv.add("AWP | Alpha Two", qty=1)
    inv.save()

    summary = inv.summary()
    assert summary.total_cost == pytest.approx(0.50)
    assert summary.total_value == pytest.approx(0.50)
    assert summary.total_profit == pytest.approx(0.0)
    assert len(summary.rows) == 2
    assert summary.rows[0].profit_percent == pytest.approx(0.0)


def test_profit_calculation(small_catalog: Catalog, tmp_path: Path) -> None:
    inv = Inventory.load(tmp_path / "inv.json", small_catalog)
    inv.add("a1", qty=2, buy_price=0.05)  # рынок 0.10 -> +0.10 (100%)
    inv.add("a1", qty=1, buy_price=0.20)  # рынок 0.10 -> -0.10 (-50%)
    summary = inv.summary()

    assert summary.total_cost == pytest.approx(0.30)
    assert summary.total_value == pytest.approx(0.30)
    assert summary.total_profit == pytest.approx(0.0)
    first, second = summary.rows
    assert first.buy_total == pytest.approx(0.10)
    assert first.market_total == pytest.approx(0.20)
    assert first.profit == pytest.approx(0.10)
    assert first.profit_percent == pytest.approx(100.0)
    assert second.profit == pytest.approx(-0.10)
    assert second.profit_percent == pytest.approx(-50.0)


def test_remove_partial_and_all(small_catalog: Catalog, tmp_path: Path) -> None:
    inv = Inventory.load(tmp_path / "inv.json", small_catalog)
    inv.add("a1", qty=2, buy_price=0.05)
    inv.add("a1", qty=3, buy_price=0.07)

    assert inv.remove("a1", qty=1) == 1  # списывается с последней записи
    assert [e.quantity for e in inv.entries] == [2, 2]

    assert inv.remove("a1") == 4
    assert inv.entries == []

    with pytest.raises(InventoryError):
        inv.remove("a1")


def test_remove_more_than_available(small_catalog: Catalog, tmp_path: Path) -> None:
    inv = Inventory.load(tmp_path / "inv.json", small_catalog)
    inv.add("a1", qty=2)
    with pytest.raises(InventoryError):
        inv.remove("a1", qty=3)
    assert inv.entries[0].quantity == 2


def test_add_validation(small_catalog: Catalog, tmp_path: Path) -> None:
    inv = Inventory.load(tmp_path / "inv.json", small_catalog)
    with pytest.raises(CatalogError):
        inv.add("неизвестный скин")
    with pytest.raises(InventoryError):
        inv.add("a1", qty=0)
    with pytest.raises(InventoryError):
        inv.add("a1", qty=-2)
    with pytest.raises(InventoryError):
        inv.add("a1", buy_price=-1)
    with pytest.raises(InventoryError):
        inv.add("a1", wear=1.5)
    with pytest.raises(InventoryError):
        inv.add("a1", wear=-0.1)

    entry = inv.add("a1", qty=1, wear=0.1234, note="проверка")
    assert entry.wear == pytest.approx(0.1234)
    assert entry.note == "проверка"
    assert entry.added_at  # ISO-время заполнено


def test_persistence_roundtrip(small_catalog: Catalog, tmp_path: Path) -> None:
    path = tmp_path / "sub" / "inv.json"
    inv = Inventory.load(path, small_catalog)
    inv.add("a1", qty=2, buy_price=0.05, wear=0.15, note="первая")
    inv.add("ac1", qty=1)
    inv.save()

    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["version"] == 1 and len(raw["items"]) == 2

    loaded = Inventory.load(path, small_catalog)
    assert len(loaded.entries) == 2
    assert loaded.entries[0].note == "первая"
    assert loaded.entries[0].wear == pytest.approx(0.15)
    assert loaded.entries[1].skin_id == "ac1"
    assert loaded.summary().total_cost == pytest.approx(50.10)
    assert not list(tmp_path.glob("sub/*.tmp"))


def test_load_empty_and_corrupted_inventory(small_catalog: Catalog, tmp_path: Path) -> None:
    missing = tmp_path / "missing.json"
    assert Inventory.load(missing, small_catalog).entries == []

    empty = tmp_path / "empty.json"
    empty.write_text("   ", encoding="utf-8")
    assert Inventory.load(empty, small_catalog).entries == []

    corrupted = tmp_path / "corrupted.json"
    corrupted.write_text("{не json", encoding="utf-8")
    with pytest.raises(InventoryError):
        Inventory.load(corrupted, small_catalog)

    unknown = tmp_path / "unknown.json"
    unknown.write_text(json.dumps({"version": 1, "items": [{"skin_id": "nope", "quantity": 1, "buy_price": 1}]}), encoding="utf-8")
    with pytest.raises(InventoryError):
        Inventory.load(unknown, small_catalog)

    bad_qty = tmp_path / "bad_qty.json"
    bad_qty.write_text(json.dumps({"version": 1, "items": [{"skin_id": "a1", "quantity": 0, "buy_price": 1}]}), encoding="utf-8")
    with pytest.raises(InventoryError):
        Inventory.load(bad_qty, small_catalog)


def test_default_inventory_path_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("CS2_SKIN_TOOL_HOME", str(tmp_path))
    assert default_inventory_path() == tmp_path / "inventory.json"
    monkeypatch.delenv("CS2_SKIN_TOOL_HOME")
    assert default_inventory_path().name == "inventory.json"


def test_summary_to_dict(small_catalog: Catalog, tmp_path: Path) -> None:
    inv = Inventory.load(tmp_path / "inv.json", small_catalog)
    inv.add("a1", qty=2, buy_price=0.05)
    data = inv.summary().to_dict()
    assert data["total_cost"] == pytest.approx(0.10)
    assert data["total_value"] == pytest.approx(0.20)
    assert data["total_profit"] == pytest.approx(0.10)
    assert data["roi_percent"] == pytest.approx(100.0)
    assert data["rows"][0]["full_name"] == "AK-47 | Alpha One"
