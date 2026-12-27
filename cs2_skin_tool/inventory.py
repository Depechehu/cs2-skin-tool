"""Учёт инвентаря скинов: добавление, списание, оценка и итоги."""

from __future__ import annotations

import json
import math
import os
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .catalog import Catalog, Skin

INVENTORY_VERSION = 1


class InventoryError(ValueError):
    """Ошибка работы с инвентарём."""


def default_inventory_path() -> Path:
    """Путь к файлу инвентаря по умолчанию.

    Переменная окружения CS2_SKIN_TOOL_HOME переопределяет каталог данных
    (удобно для тестов и переносимых сборок).
    """
    home = os.environ.get("CS2_SKIN_TOOL_HOME", "").strip()
    if home:
        return Path(home) / "inventory.json"
    if os.name == "nt":
        base = os.environ.get("APPDATA") or str(Path.home())
        return Path(base) / "cs2-skin-tool" / "inventory.json"
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "cs2-skin-tool" / "inventory.json"


def _validate_quantity(qty: Any) -> int:
    if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
        raise InventoryError("Количество должно быть положительным целым числом")
    return qty


def _validate_money(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise InventoryError(f"{label} должна быть неотрицательным числом")
    return float(value)


def _validate_wear(wear: Any) -> float | None:
    if wear is None:
        return None
    if isinstance(wear, bool) or not isinstance(wear, (int, float)) or not math.isfinite(wear):
        raise InventoryError("Износ должен быть числом от 0 до 1")
    if not 0.0 <= float(wear) <= 1.0:
        raise InventoryError("Износ должен быть в диапазоне 0..1")
    return float(wear)


@dataclass
class InventoryEntry:
    """Запись инвентаря: сколько единиц скина куплено и по какой цене."""

    skin_id: str
    quantity: int
    buy_price: float
    wear: float | None = None
    note: str = ""
    added_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class InventoryRow:
    """Строка отчёта по записи инвентаря."""

    entry: InventoryEntry
    skin: Skin
    buy_total: float
    market_unit: float
    market_total: float
    profit: float
    profit_percent: float | None


@dataclass
class InventorySummary:
    """Сводка по инвентарю."""

    rows: list[InventoryRow]
    total_cost: float
    total_value: float
    total_profit: float
    roi_percent: float | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "rows": [
                {
                    "skin_id": row.skin.id,
                    "full_name": row.skin.full_name,
                    "collection": row.skin.collection,
                    "rarity": row.skin.rarity,
                    "quantity": row.entry.quantity,
                    "wear": row.entry.wear,
                    "note": row.entry.note,
                    "added_at": row.entry.added_at,
                    "buy_price": row.entry.buy_price,
                    "market_unit": row.market_unit,
                    "buy_total": round(row.buy_total, 4),
                    "market_total": round(row.market_total, 4),
                    "profit": round(row.profit, 4),
                    "profit_percent": None if row.profit_percent is None else round(row.profit_percent, 2),
                }
                for row in self.rows
            ],
            "total_cost": round(self.total_cost, 4),
            "total_value": round(self.total_value, 4),
            "total_profit": round(self.total_profit, 4),
            "roi_percent": None if self.roi_percent is None else round(self.roi_percent, 2),
        }


class Inventory:
    """Инвентарь скинов, привязанный к каталогу и JSON-файлу."""

    def __init__(self, path: str | Path, catalog: Catalog, entries: list[InventoryEntry] | None = None):
        self.path = Path(path)
        self.catalog = catalog
        self.entries: list[InventoryEntry] = list(entries or [])

    @classmethod
    def load(cls, path: str | Path, catalog: Catalog) -> "Inventory":
        path = Path(path)
        if not path.exists():
            return cls(path, catalog, [])
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise InventoryError(f"Не удалось прочитать файл инвентаря {path}: {exc}") from exc
        if not text.strip():
            return cls(path, catalog, [])
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise InventoryError(f"Файл инвентаря {path} — некорректный JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise InventoryError("Файл инвентаря должен содержать объект JSON")
        items = data.get("items", [])
        if not isinstance(items, list):
            raise InventoryError("Поле items в файле инвентаря должно быть массивом")
        entries: list[InventoryEntry] = []
        for index, item in enumerate(items, start=1):
            if not isinstance(item, dict):
                raise InventoryError(f"Запись инвентаря #{index} должна быть объектом")
            try:
                skin_id = str(item["skin_id"])
                quantity = _validate_quantity(item.get("quantity", 0))
                buy_price = _validate_money(item.get("buy_price"), "Цена покупки")
                wear = _validate_wear(item.get("wear"))
                note = str(item.get("note") or "")
                added_at = str(item.get("added_at") or "")
            except (KeyError, InventoryError) as exc:
                raise InventoryError(f"Некорректная запись инвентаря #{index}: {exc}") from exc
            try:
                catalog.get(skin_id)
            except Exception as exc:  # CatalogError
                raise InventoryError(f"Запись #{index}: скин «{skin_id}» отсутствует в каталоге") from exc
            entries.append(InventoryEntry(skin_id, quantity, buy_price, wear, note, added_at))
        return cls(path, catalog, entries)

    def add(
        self,
        skin_key: str,
        qty: int = 1,
        buy_price: float | None = None,
        wear: float | None = None,
        note: str = "",
    ) -> InventoryEntry:
        skin = self.catalog.get(skin_key)
        qty = _validate_quantity(qty)
        if buy_price is None:
            buy_price = skin.price_usd
        else:
            buy_price = _validate_money(buy_price, "Цена покупки")
        wear = _validate_wear(wear)
        entry = InventoryEntry(
            skin_id=skin.id,
            quantity=qty,
            buy_price=buy_price,
            wear=wear,
            note=str(note or ""),
            added_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        )
        self.entries.append(entry)
        return entry

    def remove(self, skin_key: str, qty: int | None = None) -> int:
        """Списывает qty единиц скина (или все, если qty=None) с последних записей."""
        skin = self.catalog.get(skin_key)
        indices = [i for i, e in enumerate(self.entries) if e.skin_id == skin.id]
        if not indices:
            raise InventoryError(f"В инвентаре нет скина «{skin.full_name}»")
        available = sum(self.entries[i].quantity for i in indices)
        if qty is None:
            removed = available
        else:
            qty = _validate_quantity(qty)
            if qty > available:
                raise InventoryError(f"Нельзя списать {qty} шт.: в инвентаре только {available} шт. «{skin.full_name}»")
            removed = qty
        remaining = removed
        for i in reversed(indices):
            entry = self.entries[i]
            take = min(entry.quantity, remaining)
            entry.quantity -= take
            remaining -= take
            if entry.quantity == 0:
                del self.entries[i]
            if remaining == 0:
                break
        return removed

    def summary(self) -> InventorySummary:
        rows: list[InventoryRow] = []
        total_cost = 0.0
        total_value = 0.0
        for entry in self.entries:
            skin = self.catalog.get(entry.skin_id)
            buy_total = entry.quantity * entry.buy_price
            market_unit = skin.price_usd
            market_total = entry.quantity * market_unit
            profit = market_total - buy_total
            profit_percent = (profit / buy_total * 100.0) if buy_total > 0 else None
            rows.append(
                InventoryRow(
                    entry=entry,
                    skin=skin,
                    buy_total=buy_total,
                    market_unit=market_unit,
                    market_total=market_total,
                    profit=profit,
                    profit_percent=profit_percent,
                )
            )
            total_cost += buy_total
            total_value += market_total
        total_profit = total_value - total_cost
        roi_percent = (total_profit / total_cost * 100.0) if total_cost > 0 else None
        return InventorySummary(rows, total_cost, total_value, total_profit, roi_percent)

    def save(self) -> None:
        """Атомарно сохраняет инвентарь в JSON."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": INVENTORY_VERSION,
            "items": [entry.to_dict() for entry in self.entries],
        }
        tmp_path = self.path.with_name(self.path.name + ".tmp")
        tmp_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp_path, self.path)
