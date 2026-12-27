from __future__ import annotations

import csv
import io
from datetime import datetime
from pathlib import Path

from cs2_skin_tool.catalog import Catalog
from cs2_skin_tool.inventory import Inventory
from cs2_skin_tool.reports import (
    catalog_to_csv,
    catalog_to_html,
    inventory_to_csv,
    inventory_to_html,
    write_report_file,
)


def test_catalog_to_csv(small_catalog: Catalog) -> None:
    text = catalog_to_csv(small_catalog.skins)
    rows = list(csv.reader(io.StringIO(text), delimiter=";"))
    assert rows[0][0] == "ID"
    assert len(rows) == len(small_catalog) + 1
    assert any(r[1] == "AK-47" and r[2] == "Alpha One" for r in rows[1:])


def test_inventory_to_csv_and_html(small_catalog: Catalog, tmp_path: Path) -> None:
    inv = Inventory.load(tmp_path / "inv.json", small_catalog)
    inv.add("a1", qty=2, buy_price=0.05, wear=0.1234, note="<b>test</b> & co")
    summary = inv.summary()

    csv_text = inventory_to_csv(summary)
    rows = list(csv.reader(io.StringIO(csv_text), delimiter=";"))
    assert rows[0][0] == "Скин"
    assert rows[1][0] == "AK-47 | Alpha One"
    assert rows[1][4] == "2"
    assert rows[1][5] == "0.1234"
    assert rows[1][10] == "0.10"
    assert rows[-1][0] == "ИТОГО"
    assert rows[-1][8] == "0.10"

    html_text = inventory_to_html(summary, generated=datetime(2026, 12, 27, 12, 0))
    assert "<!DOCTYPE html>" in html_text
    assert "AK-47 | Alpha One" in html_text
    assert "&lt;b&gt;test&lt;/b&gt; &amp; co" in html_text
    assert "<b>test</b>" not in html_text
    assert 'class="value pos"' in html_text
    assert "27.12.2026 12:00" in html_text


def test_inventory_html_empty(small_catalog: Catalog, tmp_path: Path) -> None:
    inv = Inventory.load(tmp_path / "inv.json", small_catalog)
    text = inventory_to_html(inv.summary())
    assert "Инвентарь пуст" in text
    assert "<table>" not in text


def test_catalog_to_html(small_catalog: Catalog) -> None:
    text = catalog_to_html(small_catalog.skins, generated=datetime(2026, 1, 2, 3, 4))
    assert "Каталог скинов" in text
    assert "AK-47 | Alpha One" in text
    assert 'Скинов в выборке</div><div class="value">8</div>' in text
    assert "02.01.2026 03:04" in text


def test_catalog_html_empty(small_catalog: Catalog) -> None:
    text = catalog_to_html([], generated=datetime(2026, 1, 2, 3, 4))
    assert "скинов не найдено" in text.lower()


def test_write_report_file_bom_and_dirs(tmp_path: Path) -> None:
    csv_path = tmp_path / "nested" / "dir" / "report.csv"
    write_report_file(csv_path, "col1;col2\r\n1;2\r\n", csv_mode=True)
    raw = csv_path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")
    assert csv_path.read_text(encoding="utf-8-sig") == "col1;col2\n1;2\n"

    html_path = tmp_path / "other" / "report.html"
    write_report_file(html_path, "<!DOCTYPE html><title>Тест</title>", csv_mode=False)
    assert html_path.read_text(encoding="utf-8").startswith("<!DOCTYPE html>")
