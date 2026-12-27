from __future__ import annotations

import json
from pathlib import Path

import pytest

from cs2_skin_tool import __version__
from cs2_skin_tool.cli import main


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "CS2 Skin Tool" in out
    assert __version__ in out


def test_catalog_table(small_catalog_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(["catalog", "--catalog", str(small_catalog_file), "--rarity", "Mil-Spec", "--sort", "price"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "AK-47 | Alpha One" in out
    assert "Найдено скинов: 4" in out
    assert out.index("AK-47 | Alpha One") < out.index("M4A4 | Beta One")


def test_catalog_json(small_catalog_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(["catalog", "--catalog", str(small_catalog_file), "--search", "alpha", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert {d["id"] for d in data} == {"a1", "a2", "ar1", "ar2", "ac1"}


def test_catalog_export_files(small_catalog_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    csv_out = tmp_path / "catalog.csv"
    rc = main(["catalog", "--catalog", str(small_catalog_file), "--out", str(csv_out)])
    assert rc == 0
    assert csv_out.exists()
    assert "ID;Оружие;Скин" in csv_out.read_text(encoding="utf-8-sig")

    html_out = tmp_path / "catalog.html"
    rc = main(["catalog", "--catalog", str(small_catalog_file), "--weapon", "AWP", "--out", str(html_out)])
    assert rc == 0
    assert "AWP | Alpha Two" in html_out.read_text(encoding="utf-8")


def test_catalog_nothing_found(small_catalog_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(["catalog", "--catalog", str(small_catalog_file), "--search", "zzz-no-such"])
    assert rc == 0
    assert "Ничего не найдено" in capsys.readouterr().out


def _tradeup_args(small_catalog_file: Path) -> list[str]:
    args = ["tradeup", "--catalog", str(small_catalog_file)]
    for _ in range(7):
        args += ["--skin", "a1"]
    for _ in range(3):
        args += ["--skin", "b1"]
    return args


def test_tradeup_cli(small_catalog_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(_tradeup_args(small_catalog_file))
    out = capsys.readouterr().out
    assert rc == 0
    assert "Mil-Spec → Restricted" in out
    assert "$2.00" in out
    assert "Ожидаемая прибыль" in out
    assert "Alpha Restricted" in out


def test_tradeup_cli_json_and_options(small_catalog_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    args = _tradeup_args(small_catalog_file) + ["--json"]
    for value in [0.10] * 7 + [0.30] * 3:
        args += ["--float", str(value)]
    rc = main(args)
    data = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert data["expected_value"] == pytest.approx(2.0)
    assert data["total_cost"] == pytest.approx(1.6)
    assert data["avg_float"] == pytest.approx(0.16)
    assert len(data["outcomes"]) == 3


def test_tradeup_cli_error(small_catalog_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(["tradeup", "--catalog", str(small_catalog_file), "--skin", "a1"])
    err = capsys.readouterr().err
    assert rc == 1
    assert "ровно 10" in err


def test_inventory_cli_flow(small_catalog_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    inv_file = tmp_path / "inv.json"
    common = ["--catalog", str(small_catalog_file), "--file", str(inv_file)]

    rc = main(["inv", "add", "a1", "--qty", "2", "--buy", "0.05", "--wear", "0.1234", "--note", "проба", *common])
    assert rc == 0
    assert "Добавлено: 2 × AK-47 | Alpha One" in capsys.readouterr().out
    assert inv_file.exists()

    rc = main(["inv", "list", "--json", *common])
    data = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert data["total_cost"] == pytest.approx(0.10)
    assert data["total_value"] == pytest.approx(0.20)
    assert data["total_profit"] == pytest.approx(0.10)
    assert data["rows"][0]["quantity"] == 2
    assert data["rows"][0]["note"] == "проба"

    rc = main(["inv", "list", *common])
    out = capsys.readouterr().out
    assert rc == 0
    assert "AK-47 | Alpha One" in out
    assert "ROI +100.00%" in out

    rc = main(["inv", "remove", "a1", "--qty", "1", *common])
    assert rc == 0
    assert "Списано: 1 × AK-47 | Alpha One" in capsys.readouterr().out

    csv_out = tmp_path / "report.csv"
    rc = main(["inv", "export", "--out", str(csv_out), *common])
    assert rc == 0
    assert csv_out.exists()
    assert "AK-47 | Alpha One" in csv_out.read_text(encoding="utf-8-sig")

    html_out = tmp_path / "report.html"
    rc = main(["inv", "export", "--out", str(html_out), *common])
    assert rc == 0
    html_text = html_out.read_text(encoding="utf-8")
    assert "AK-47 | Alpha One" in html_text
    assert "Отчёт по инвентарю" in html_text


def test_inventory_cli_empty_list(small_catalog_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    common = ["--catalog", str(small_catalog_file), "--file", str(tmp_path / "inv.json")]
    rc = main(["inv", "list", *common])
    assert rc == 0
    assert "Инвентарь пуст" in capsys.readouterr().out


def test_inventory_cli_errors(small_catalog_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    common = ["--catalog", str(small_catalog_file), "--file", str(tmp_path / "inv.json")]

    rc = main(["inv", "add", "a1", "--qty", "0", *common])
    assert rc == 1
    assert "Количество" in capsys.readouterr().err

    rc = main(["inv", "add", "nope", *common])
    assert rc == 1
    assert "не найден" in capsys.readouterr().err

    rc = main(["inv", "remove", "a1", *common])
    assert rc == 1
    assert "нет скина" in capsys.readouterr().err


def test_default_catalog_via_cli(capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(["catalog", "--search", "Dragon Lore", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert len(data) == 1
    assert data[0]["id"] == "cobblestone-awp-dragon-lore"
