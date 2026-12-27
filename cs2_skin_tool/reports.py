"""Экспорт каталога и инвентаря в CSV и автономный HTML."""

from __future__ import annotations

import csv
import html
import io
from datetime import datetime
from pathlib import Path
from typing import Sequence

from .catalog import Skin
from .inventory import InventorySummary
from .utils import format_percent


def _now_label(moment: datetime | None = None) -> str:
    return (moment or datetime.now()).strftime("%d.%m.%Y %H:%M")


def catalog_to_csv(skins: Sequence[Skin]) -> str:
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    writer.writerow(["ID", "Оружие", "Скин", "Коллекция", "Редкость", "Мин. износ", "Макс. износ", "Цена, USD"])
    for s in skins:
        writer.writerow(
            [s.id, s.weapon, s.name, s.collection, s.rarity, f"{s.min_float:.2f}", f"{s.max_float:.2f}", f"{s.price_usd:.2f}"]
        )
    return buf.getvalue()


def inventory_to_csv(summary: InventorySummary) -> str:
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    writer.writerow(
        [
            "Скин",
            "Оружие",
            "Коллекция",
            "Редкость",
            "Количество",
            "Износ",
            "Цена покупки, USD",
            "Текущая цена, USD",
            "Куплено, USD",
            "Сейчас, USD",
            "Прибыль, USD",
            "Прибыль, %",
            "Заметка",
        ]
    )
    for row in summary.rows:
        s = row.skin
        writer.writerow(
            [
                s.full_name,
                s.weapon,
                s.collection,
                s.rarity,
                str(row.entry.quantity),
                "" if row.entry.wear is None else f"{row.entry.wear:.4f}",
                f"{row.entry.buy_price:.2f}",
                f"{row.market_unit:.2f}",
                f"{row.buy_total:.2f}",
                f"{row.market_total:.2f}",
                f"{row.profit:.2f}",
                "" if row.profit_percent is None else f"{row.profit_percent:.2f}",
                row.entry.note,
            ]
        )
    if summary.rows:
        writer.writerow([])
        writer.writerow(["ИТОГО", "", "", "", "", "", "", "", f"{summary.total_cost:.2f}", f"{summary.total_value:.2f}", f"{summary.total_profit:.2f}", "" if summary.roi_percent is None else f"{summary.roi_percent:.2f}", ""])
    return buf.getvalue()


def _sign_class(value: float) -> str:
    if value > 0:
        return "pos"
    if value < 0:
        return "neg"
    return ""


def _html_page(title: str, subtitle: str, body: str, generated: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
:root {{ color-scheme: dark; --bg:#0e1116; --panel:#161b22; --border:#2a313c; --text:#e6edf3; --muted:#8b949e; --accent:#ff8a00; --green:#3fb950; --red:#f85149; }}
* {{ box-sizing: border-box; }}
body {{ margin:0; background:var(--bg); color:var(--text); font:14px/1.5 "Segoe UI", Roboto, Arial, sans-serif; }}
header {{ padding:28px 24px 18px; border-bottom:1px solid var(--border); background:linear-gradient(135deg, #14181f 0%, #1d1409 100%); }}
header .brand {{ color:var(--accent); font-weight:700; letter-spacing:.08em; text-transform:uppercase; font-size:12px; }}
header h1 {{ margin:6px 0 4px; font-size:26px; }}
header p {{ margin:0; color:var(--muted); }}
main {{ max-width:1200px; margin:0 auto; padding:24px; }}
.cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin-bottom:20px; }}
.card {{ background:var(--panel); border:1px solid var(--border); border-radius:10px; padding:14px 16px; }}
.card .label {{ color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:.04em; }}
.card .value {{ font-size:22px; font-weight:700; margin-top:4px; }}
.pos {{ color:var(--green); }}
.neg {{ color:var(--red); }}
table {{ width:100%; border-collapse:collapse; background:var(--panel); border:1px solid var(--border); border-radius:10px; overflow:hidden; font-size:13px; }}
th, td {{ padding:9px 12px; text-align:left; border-bottom:1px solid var(--border); vertical-align:top; }}
th {{ color:var(--muted); font-weight:600; font-size:12px; text-transform:uppercase; letter-spacing:.03em; background:#12171d; }}
tr:last-child td {{ border-bottom:none; }}
td.num, th.num {{ text-align:right; white-space:nowrap; }}
.tag {{ display:inline-block; padding:1px 8px; border-radius:999px; font-size:11px; border:1px solid var(--border); color:var(--muted); white-space:nowrap; }}
.empty {{ background:var(--panel); border:1px dashed var(--border); border-radius:10px; padding:32px; text-align:center; color:var(--muted); }}
footer {{ max-width:1200px; margin:0 auto; padding:8px 24px 32px; color:var(--muted); font-size:12px; }}
code {{ background:#0d1117; border:1px solid var(--border); border-radius:4px; padding:1px 5px; }}
</style>
</head>
<body>
<header>
  <div class="brand">CS2 Skin Tool</div>
  <h1>{html.escape(title)}</h1>
  <p>{html.escape(subtitle)}</p>
</header>
<main>
{body}
</main>
<footer>Сформировано: {html.escape(generated)}. Встроенные цены — демонстрационные, не являются котировками Steam Market. Инструмент не связан с Valve и не изменяет игру.</footer>
</body>
</html>
"""


def inventory_to_html(
    summary: InventorySummary,
    title: str = "Инвентарь",
    generated: datetime | None = None,
) -> str:
    stamp = _now_label(generated)
    if not summary.rows:
        body = (
            '<div class="empty">Инвентарь пуст. Добавьте скины командой '
            "<code>cs2-skin-tool inv add</code>.</div>"
        )
    else:
        cards = (
            '<div class="cards">'
            f'<div class="card"><div class="label">Куплено</div><div class="value">{summary.total_cost:.2f} $</div></div>'
            f'<div class="card"><div class="label">Текущая стоимость</div><div class="value">{summary.total_value:.2f} $</div></div>'
            f'<div class="card"><div class="label">Прибыль</div><div class="value {_sign_class(summary.total_profit)}">{summary.total_profit:+.2f} $</div></div>'
            f'<div class="card"><div class="label">ROI</div><div class="value {_sign_class(summary.total_profit)}">{format_percent(summary.roi_percent)}</div></div>'
            "</div>"
        )
        rows_html: list[str] = []
        for row in summary.rows:
            s = row.skin
            wear = "—" if row.entry.wear is None else f"{row.entry.wear:.4f}"
            cls = _sign_class(row.profit)
            rows_html.append(
                "<tr>"
                f"<td><strong>{html.escape(s.full_name)}</strong><br>"
                f'<span class="tag">{html.escape(s.collection)}</span> '
                f'<span class="tag">{html.escape(s.rarity)}</span></td>'
                f'<td class="num">{row.entry.quantity}</td>'
                f'<td class="num">{wear}</td>'
                f'<td class="num">{row.entry.buy_price:.2f} $</td>'
                f'<td class="num">{row.market_unit:.2f} $</td>'
                f'<td class="num">{row.buy_total:.2f} $</td>'
                f'<td class="num">{row.market_total:.2f} $</td>'
                f'<td class="num {cls}">{row.profit:+.2f} $</td>'
                f'<td class="num {cls}">{format_percent(row.profit_percent)}</td>'
                f"<td>{html.escape(row.entry.note)}</td>"
                "</tr>"
            )
        body = cards + (
            "<table><thead><tr>"
            "<th>Скин</th>"
            '<th class="num">Кол-во</th>'
            '<th class="num">Износ</th>'
            '<th class="num">Покупка</th>'
            '<th class="num">Сейчас</th>'
            '<th class="num">Куплено</th>'
            '<th class="num">Стоимость</th>'
            '<th class="num">Прибыль</th>'
            '<th class="num">Прибыль, %</th>'
            "<th>Заметка</th>"
            "</tr></thead><tbody>" + "".join(rows_html) + "</tbody></table>"
        )
    return _html_page(title, f"Отчёт по инвентарю · {stamp}", body, stamp)


def catalog_to_html(
    skins: Sequence[Skin],
    title: str = "Каталог скинов",
    generated: datetime | None = None,
) -> str:
    stamp = _now_label(generated)
    if not skins:
        body = '<div class="empty">По выбранным фильтрам скинов не найдено.</div>'
    else:
        avg_price = sum(s.price_usd for s in skins) / len(skins)
        cards = (
            '<div class="cards">'
            f'<div class="card"><div class="label">Скинов в выборке</div><div class="value">{len(skins)}</div></div>'
            f'<div class="card"><div class="label">Средняя цена</div><div class="value">{avg_price:.2f} $</div></div>'
            f'<div class="card"><div class="label">Дешевле всего</div><div class="value">{min(s.price_usd for s in skins):.2f} $</div></div>'
            f'<div class="card"><div class="label">Дороже всего</div><div class="value">{max(s.price_usd for s in skins):.2f} $</div></div>'
            "</div>"
        )
        rows_html: list[str] = []
        for s in skins:
            rows_html.append(
                "<tr>"
                f"<td><strong>{html.escape(s.full_name)}</strong><br><code>{html.escape(s.id)}</code></td>"
                f"<td>{html.escape(s.collection)}</td>"
                f'<td><span class="tag">{html.escape(s.rarity)}</span></td>'
                f'<td class="num">{s.min_float:.2f}–{s.max_float:.2f}</td>'
                f'<td class="num">{s.price_usd:.2f} $</td>'
                "</tr>"
            )
        body = cards + (
            "<table><thead><tr>"
            "<th>Скин</th><th>Коллекция</th><th>Редкость</th>"
            '<th class="num">Износ</th><th class="num">Цена</th>'
            "</tr></thead><tbody>" + "".join(rows_html) + "</tbody></table>"
        )
    return _html_page(title, f"Каталог скинов · {stamp}", body, stamp)


def write_report_file(path: str | Path, content: str, csv_mode: bool = False) -> Path:
    """Записывает отчёт; CSV сохраняется в UTF-8 с BOM для Excel."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    encoding = "utf-8-sig" if csv_mode else "utf-8"
    with open(path, "w", encoding=encoding, newline="") as fh:
        fh.write(content)
    return path
