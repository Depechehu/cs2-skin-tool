"""Загрузка, проверка и поиск по каталогу скинов CS2."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from .utils import slugify

RARITIES: tuple[str, ...] = (
    "Consumer",
    "Industrial",
    "Mil-Spec",
    "Restricted",
    "Classified",
    "Covert",
    "Exceedingly Rare",
)

NEXT_RARITY: dict[str, str] = {r: RARITIES[i + 1] for i, r in enumerate(RARITIES[:-1])}
RARITY_ORDER: dict[str, int] = {r: i for i, r in enumerate(RARITIES)}


class CatalogError(ValueError):
    """Ошибка чтения или использования каталога скинов."""


@dataclass(frozen=True)
class Skin:
    """Одна запись каталога: оружие, скин, коллекция, редкость, диапазон износа и цена."""

    id: str
    weapon: str
    name: str
    collection: str
    rarity: str
    min_float: float
    max_float: float
    price_usd: float

    @property
    def full_name(self) -> str:
        return f"{self.weapon} | {self.name}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "weapon": self.weapon,
            "name": self.name,
            "collection": self.collection,
            "rarity": self.rarity,
            "min_float": self.min_float,
            "max_float": self.max_float,
            "price_usd": self.price_usd,
        }


def default_catalog_path() -> Path:
    """Путь к встроенному каталогу (учитывает сборку PyInstaller)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "cs2_skin_tool" / "data" / "skins.json"
    return Path(__file__).resolve().parent / "data" / "skins.json"


def _parse_skin(item: Any, index: int) -> Skin:
    if not isinstance(item, dict):
        raise CatalogError(f"Некорректная запись каталога #{index}: ожидался объект")
    try:
        weapon = str(item["weapon"]).strip()
        name = str(item["name"]).strip()
        collection = str(item["collection"]).strip()
        rarity = str(item["rarity"]).strip()
        min_float = float(item["min_float"])
        max_float = float(item["max_float"])
        price_usd = float(item["price_usd"])
    except (KeyError, TypeError, ValueError) as exc:
        raise CatalogError(f"Некорректная запись каталога #{index}: {exc}") from exc
    if not weapon or not name or not collection:
        raise CatalogError(f"Некорректная запись каталога #{index}: пустое оружие, название или коллекция")
    if rarity not in RARITIES:
        raise CatalogError(f"Запись #{index}: неизвестная редкость «{rarity}»")
    if min_float < 0 or max_float > 1 or min_float >= max_float:
        raise CatalogError(f"Запись #{index}: некорректный диапазон износа {min_float}–{max_float}")
    if price_usd < 0:
        raise CatalogError(f"Запись #{index}: отрицательная цена")
    skin_id = str(item.get("id") or "").strip() or slugify(f"{collection} {weapon} {name}")
    return Skin(
        id=skin_id,
        weapon=weapon,
        name=name,
        collection=collection,
        rarity=rarity,
        min_float=min_float,
        max_float=max_float,
        price_usd=price_usd,
    )


class Catalog:
    """Коллекция скинов с валидацией, поиском и фильтрацией."""

    def __init__(self, skins: Iterable[Skin]):
        self.skins: tuple[Skin, ...] = tuple(skins)
        by_id: dict[str, Skin] = {}
        for skin in self.skins:
            if skin.id in by_id:
                raise CatalogError(f"Дублирующийся id скина: {skin.id}")
            by_id[skin.id] = skin
        self._by_id = by_id

    @classmethod
    def load(cls, path: str | Path | None = None) -> "Catalog":
        path = Path(path) if path is not None else default_catalog_path()
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise CatalogError(f"Не удалось прочитать каталог {path}: {exc}") from exc
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise CatalogError(f"Каталог {path} — некорректный JSON: {exc}") from exc
        if isinstance(data, dict):
            items = data.get("skins")
        else:
            items = data
        if not isinstance(items, list) or not items:
            raise CatalogError("Каталог должен содержать непустой массив скинов")
        return cls(_parse_skin(item, i + 1) for i, item in enumerate(items))

    def __len__(self) -> int:
        return len(self.skins)

    def get(self, key: str) -> Skin:
        """Находит скин по id, полному названию («AK-47 | Redline») или короткому имени."""
        key = (key or "").strip()
        if not key:
            raise CatalogError("Пустой идентификатор или название скина")
        if key in self._by_id:
            return self._by_id[key]
        needle = key.casefold()
        exact = [s for s in self.skins if s.full_name.casefold() == needle or s.name.casefold() == needle]
        if len(exact) == 1:
            return exact[0]
        if len(exact) > 1:
            options = "; ".join(f"{s.id} ({s.full_name}, {s.collection})" for s in exact)
            raise CatalogError(f"Неоднозначное название «{key}»: подходит {options}")
        raise CatalogError(f"Скин «{key}» не найден в каталоге")

    def filter(
        self,
        *,
        weapon: str | None = None,
        rarity: str | None = None,
        collection: str | None = None,
        search: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        sort: str = "name",
    ) -> list[Skin]:
        result = list(self.skins)
        if weapon:
            w = weapon.strip().casefold()
            result = [s for s in result if s.weapon.casefold() == w]
        if rarity:
            r = rarity.strip().casefold()
            result = [s for s in result if s.rarity.casefold() == r]
        if collection:
            c = collection.strip().casefold()
            result = [s for s in result if s.collection.casefold() == c]
        if search:
            q = search.strip().casefold()
            result = [
                s
                for s in result
                if q in s.full_name.casefold() or q in s.collection.casefold() or q in s.id.casefold()
            ]
        if min_price is not None:
            result = [s for s in result if s.price_usd >= min_price]
        if max_price is not None:
            result = [s for s in result if s.price_usd <= max_price]
        if sort == "name":
            result.sort(key=lambda s: (s.full_name.casefold(), s.collection.casefold()))
        elif sort == "price":
            result.sort(key=lambda s: (s.price_usd, s.full_name.casefold()))
        elif sort == "price-desc":
            result.sort(key=lambda s: (-s.price_usd, s.full_name.casefold()))
        elif sort == "rarity":
            result.sort(key=lambda s: (RARITY_ORDER.get(s.rarity, 99), s.full_name.casefold()))
        else:
            raise CatalogError(f"Неизвестный способ сортировки: {sort}")
        return result

    def collections(self) -> list[str]:
        return sorted({s.collection for s in self.skins})

    def weapons(self) -> list[str]:
        return sorted({s.weapon for s in self.skins})

    def rarities(self) -> list[str]:
        return [r for r in RARITIES if any(s.rarity == r for s in self.skins)]

    def by_collection_rarity(self, collection: str, rarity: str) -> list[Skin]:
        return [s for s in self.skins if s.collection == collection and s.rarity == rarity]
