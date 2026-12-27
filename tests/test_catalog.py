from __future__ import annotations

import json
from pathlib import Path

import pytest

from cs2_skin_tool.catalog import NEXT_RARITY, Catalog, CatalogError, Skin


def test_default_catalog_loads(default_catalog: Catalog) -> None:
    assert len(default_catalog) >= 60
    assert "The Phoenix Collection" in default_catalog.collections()
    assert "AK-47" in default_catalog.weapons()
    assert "Covert" in default_catalog.rarities()
    ids = [s.id for s in default_catalog.skins]
    assert len(set(ids)) == len(ids)
    for skin in default_catalog.skins:
        assert 0.0 <= skin.min_float < skin.max_float <= 1.0
        assert skin.price_usd >= 0


def test_get_by_id_and_name(default_catalog: Catalog) -> None:
    skin = default_catalog.get("phoenix-ak-47-redline")
    assert skin.full_name == "AK-47 | Redline"
    assert default_catalog.get("AK-47 | Redline") is skin
    assert default_catalog.get("ak-47 | redline") is skin
    with pytest.raises(CatalogError):  # «Redline» есть и у AK-47, и у AWP — неоднозначное имя
        default_catalog.get("Redline")
    with pytest.raises(CatalogError):
        default_catalog.get("Несуществующий скин")
    with pytest.raises(CatalogError):
        default_catalog.get("")


def test_filter_by_weapon_rarity_collection(default_catalog: Catalog) -> None:
    awps = default_catalog.filter(weapon="AWP")
    assert awps and all(s.weapon == "AWP" for s in awps)

    covert = default_catalog.filter(rarity="Covert")
    assert len(covert) == 8
    assert all(s.rarity == "Covert" for s in covert)

    phoenix = default_catalog.filter(collection="The Phoenix Collection")
    assert phoenix and all(s.collection == "The Phoenix Collection" for s in phoenix)


def test_filter_search_price_and_sort(default_catalog: Catalog) -> None:
    found = default_catalog.filter(search="asiimov")
    assert [s.id for s in found] == ["phoenix-awp-asiimov"]

    cheap = default_catalog.filter(max_price=0.20)
    assert cheap and all(s.price_usd <= 0.20 for s in cheap)

    expensive = default_catalog.filter(min_price=50.0)
    assert {s.id for s in expensive} == {
        "phoenix-awp-asiimov",
        "cobblestone-awp-dragon-lore",
        "cobblestone-m4a1-s-knight",
    }

    asc = [s.price_usd for s in default_catalog.filter(sort="price")]
    desc = [s.price_usd for s in default_catalog.filter(sort="price-desc")]
    assert asc == sorted(asc)
    assert desc == sorted(desc, reverse=True)

    with pytest.raises(CatalogError):
        default_catalog.filter(sort="unknown")


def test_default_catalog_collections_have_all_tiers(default_catalog: Catalog) -> None:
    for collection in default_catalog.collections():
        rarities = {s.rarity for s in default_catalog.filter(collection=collection)}
        assert {"Mil-Spec", "Restricted", "Classified", "Covert"} <= rarities, collection


def test_next_rarity_chain() -> None:
    assert NEXT_RARITY["Mil-Spec"] == "Restricted"
    assert NEXT_RARITY["Restricted"] == "Classified"
    assert NEXT_RARITY["Classified"] == "Covert"
    assert NEXT_RARITY["Covert"] == "Exceedingly Rare"
    assert "Exceedingly Rare" not in NEXT_RARITY


def test_duplicate_id_raises() -> None:
    data = dict(id="dup", weapon="A", name="B", collection="C", rarity="Mil-Spec", min_float=0.0, max_float=0.5, price_usd=1.0)
    with pytest.raises(CatalogError):
        Catalog([Skin(**data), Skin(**data)])


def test_load_invalid_catalogs(tmp_path: Path) -> None:
    with pytest.raises(CatalogError):
        Catalog.load(tmp_path / "missing.json")

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("не json", encoding="utf-8")
    with pytest.raises(CatalogError):
        Catalog.load(bad_json)

    empty = tmp_path / "empty.json"
    empty.write_text(json.dumps({"skins": []}), encoding="utf-8")
    with pytest.raises(CatalogError):
        Catalog.load(empty)

    bad_rarity = tmp_path / "bad_rarity.json"
    bad_rarity.write_text(
        json.dumps([{"weapon": "AK-47", "name": "Test", "collection": "C", "rarity": "Mythic", "min_float": 0, "max_float": 0.5, "price_usd": 1}]),
        encoding="utf-8",
    )
    with pytest.raises(CatalogError):
        Catalog.load(bad_rarity)

    bad_float = tmp_path / "bad_float.json"
    bad_float.write_text(
        json.dumps([{"weapon": "AK-47", "name": "Test", "collection": "C", "rarity": "Mil-Spec", "min_float": 0.7, "max_float": 0.5, "price_usd": 1}]),
        encoding="utf-8",
    )
    with pytest.raises(CatalogError):
        Catalog.load(bad_float)


def test_generated_id_is_stable(tmp_path: Path) -> None:
    path = tmp_path / "auto_id.json"
    path.write_text(
        json.dumps([{"weapon": "AK-47", "name": "Redline", "collection": "Test", "rarity": "Classified", "min_float": 0.1, "max_float": 0.7, "price_usd": 5}]),
        encoding="utf-8",
    )
    catalog = Catalog.load(path)
    assert catalog.skins[0].id == "test-ak-47-redline"
