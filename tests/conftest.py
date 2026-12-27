from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cs2_skin_tool.catalog import Catalog  # noqa: E402

SMALL_CATALOG = {
    "schema": 1,
    "currency": "USD",
    "skins": [
        {"id": "a1", "weapon": "AK-47", "name": "Alpha One", "collection": "Collection A", "rarity": "Mil-Spec", "min_float": 0.00, "max_float": 0.50, "price_usd": 0.10},
        {"id": "a2", "weapon": "AWP", "name": "Alpha Two", "collection": "Collection A", "rarity": "Mil-Spec", "min_float": 0.10, "max_float": 0.70, "price_usd": 0.20},
        {"id": "b1", "weapon": "M4A4", "name": "Beta One", "collection": "Collection B", "rarity": "Mil-Spec", "min_float": 0.20, "max_float": 0.80, "price_usd": 0.30},
        {"id": "c1", "weapon": "P90", "name": "Empty Collection", "collection": "Collection C", "rarity": "Mil-Spec", "min_float": 0.00, "max_float": 0.60, "price_usd": 0.25},
        {"id": "ar1", "weapon": "Desert Eagle", "name": "Alpha Restricted", "collection": "Collection A", "rarity": "Restricted", "min_float": 0.00, "max_float": 0.80, "price_usd": 1.00},
        {"id": "ar2", "weapon": "USP-S", "name": "Alpha Classified", "collection": "Collection A", "rarity": "Restricted", "min_float": 0.05, "max_float": 0.55, "price_usd": 3.00},
        {"id": "br1", "weapon": "AWP", "name": "Beta Restricted", "collection": "Collection B", "rarity": "Restricted", "min_float": 0.10, "max_float": 1.00, "price_usd": 2.00},
        {"id": "ac1", "weapon": "AWP", "name": "Alpha Cover", "collection": "Collection A", "rarity": "Covert", "min_float": 0.00, "max_float": 0.20, "price_usd": 50.00},
    ],
}


@pytest.fixture()
def small_catalog_file(tmp_path: Path) -> Path:
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(SMALL_CATALOG, ensure_ascii=False), encoding="utf-8")
    return path


@pytest.fixture()
def small_catalog(small_catalog_file: Path) -> Catalog:
    return Catalog.load(small_catalog_file)


@pytest.fixture()
def default_catalog() -> Catalog:
    return Catalog.load()
