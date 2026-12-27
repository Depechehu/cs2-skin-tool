"""Командный интерфейс CS2 Skin Tool."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from . import APP_NAME, __version__
from .catalog import Catalog, CatalogError
from .inventory import Inventory, InventoryError, default_inventory_path
from .reports import (
    catalog_to_csv,
    catalog_to_html,
    inventory_to_csv,
    inventory_to_html,
    write_report_file,
)
from .tradeup import TradeUpError, calculate_tradeup
from .utils import format_percent, format_usd


def _print_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    widths = [len(str(h)) for h in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(str(cell)))

    def render(cells: Sequence[str]) -> str:
        return " | ".join(str(c).ljust(widths[i]) for i, c in enumerate(cells)).rstrip()

    print(render(headers))
    print("-+-".join("-" * w for w in widths))
    for row in rows:
        print(render(row))


def _inventory_path(args: argparse.Namespace) -> Path:
    return Path(args.file) if getattr(args, "file", None) else default_inventory_path()


def _load_inventory(args: argparse.Namespace) -> Inventory:
    catalog = Catalog.load(args.catalog)
    return Inventory.load(_inventory_path(args), catalog)


def cmd_catalog(args: argparse.Namespace) -> int:
    catalog = Catalog.load(args.catalog)
    skins = catalog.filter(
        weapon=args.weapon,
        rarity=args.rarity,
        collection=args.collection,
        search=args.search,
        min_price=args.min_price,
        max_price=args.max_price,
        sort=args.sort,
    )
    if args.json:
        print(json.dumps([s.to_dict() for s in skins], ensure_ascii=False, indent=2))
        return 0

    fmt = args.format
    if args.out and not fmt:
        suffix = Path(args.out).suffix.lower()
        if suffix == ".csv":
            fmt = "csv"
        elif suffix in (".html", ".htm"):
            fmt = "html"
    fmt = fmt or "table"

    if fmt == "csv":
        content = catalog_to_csv(skins)
        if args.out:
            write_report_file(args.out, content, csv_mode=True)
            print(f"CSV сохранён: {args.out}")
        else:
            sys.stdout.write(content)
    elif fmt == "html":
        content = catalog_to_html(skins)
        if args.out:
            write_report_file(args.out, content, csv_mode=False)
            print(f"HTML сохранён: {args.out}")
        else:
            sys.stdout.write(content)
    else:
        if not skins:
            print("Ничего не найдено.")
            return 0
        headers = ["ID", "Скин", "Коллекция", "Редкость", "Износ", "Цена, $"]
        rows = [
            [
                s.id,
                s.full_name,
                s.collection,
                s.rarity,
                f"{s.min_float:.2f}–{s.max_float:.2f}",
                f"{s.price_usd:.2f}",
            ]
            for s in skins
        ]
        _print_table(headers, rows)
        print(f"\nНайдено скинов: {len(skins)}")
    return 0


def cmd_tradeup(args: argparse.Namespace) -> int:
    catalog = Catalog.load(args.catalog)
    if not args.skin:
        raise TradeUpError("Укажите 10 скинов через --skin")
    inputs = [catalog.get(key) for key in args.skin]
    result = calculate_tradeup(catalog, inputs, floats=args.floats, costs=args.costs)
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        return 0
    print(f"Трейд-ап контракт: {result.rarity} → {result.next_rarity}")
    extra = f" | Средний износ: {result.avg_float:.4f}" if result.avg_float is not None else ""
    print(f"Входов: {len(result.inputs)} | Сумма покупки: {format_usd(result.total_cost)}{extra}")
    print(f"Ожидаемая стоимость: {format_usd(result.expected_value)}")
    print(f"Ожидаемая прибыль: {format_usd(result.expected_profit)} (ROI {format_percent(result.roi_percent)})")
    print()
    print("Возможные исходы:")
    headers = ["Шанс", "Скин", "Коллекция", "Редкость", "Цена, $", "Ожид. износ"]
    rows = []
    for outcome in result.outcomes:
        rows.append(
            [
                f"{outcome.probability * 100:.2f}%",
                outcome.skin.full_name,
                outcome.skin.collection,
                outcome.skin.rarity,
                f"{outcome.skin.price_usd:.2f}",
                "" if outcome.expected_float is None else f"{outcome.expected_float:.3f}",
            ]
        )
    _print_table(headers, rows)
    return 0


def cmd_inv_add(args: argparse.Namespace) -> int:
    inv = _load_inventory(args)
    entry = inv.add(args.skin, qty=args.qty, buy_price=args.buy, wear=args.wear, note=args.note or "")
    inv.save()
    skin = inv.catalog.get(entry.skin_id)
    total = entry.quantity * entry.buy_price
    print(
        f"Добавлено: {entry.quantity} × {skin.full_name} по {format_usd(entry.buy_price)} "
        f"(итого {format_usd(total)})"
    )
    return 0


def cmd_inv_remove(args: argparse.Namespace) -> int:
    inv = _load_inventory(args)
    skin = inv.catalog.get(args.skin)
    removed = inv.remove(args.skin, qty=args.qty)
    inv.save()
    print(f"Списано: {removed} × {skin.full_name}")
    return 0


def cmd_inv_list(args: argparse.Namespace) -> int:
    inv = _load_inventory(args)
    summary = inv.summary()
    if args.json:
        print(json.dumps(summary.to_dict(), ensure_ascii=False, indent=2))
        return 0
    if not summary.rows:
        print("Инвентарь пуст.")
        return 0
    headers = ["Скин", "Кол-во", "Покупка, $", "Сейчас, $", "Прибыль, $", "Прибыль, %"]
    rows = [
        [
            row.skin.full_name,
            str(row.entry.quantity),
            f"{row.entry.buy_price:.2f}",
            f"{row.market_unit:.2f}",
            f"{row.profit:+.2f}",
            format_percent(row.profit_percent),
        ]
        for row in summary.rows
    ]
    _print_table(headers, rows)
    print()
    print(
        f"Позиций: {len(summary.rows)} | Куплено: {format_usd(summary.total_cost)} | "
        f"Сейчас: {format_usd(summary.total_value)} | Прибыль: {format_usd(summary.total_profit)} "
        f"(ROI {format_percent(summary.roi_percent)})"
    )
    return 0


def cmd_inv_export(args: argparse.Namespace) -> int:
    inv = _load_inventory(args)
    summary = inv.summary()
    fmt = args.format
    if not fmt:
        suffix = Path(args.out).suffix.lower()
        if suffix == ".csv":
            fmt = "csv"
        elif suffix in (".html", ".htm"):
            fmt = "html"
    if fmt not in ("csv", "html"):
        raise InventoryError("Укажите --format csv|html или расширение файла .csv/.html")
    if fmt == "csv":
        write_report_file(args.out, inventory_to_csv(summary), csv_mode=True)
    else:
        write_report_file(args.out, inventory_to_html(summary), csv_mode=False)
    print(f"Отчёт сохранён: {args.out} ({fmt.upper()})")
    return 0


def _add_common_inventory_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--catalog", metavar="FILE", help="путь к JSON-каталогу (по умолчанию встроенный)")
    parser.add_argument("--file", metavar="FILE", help="путь к файлу инвентаря (по умолчанию в папке данных)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cs2-skin-tool",
        description=f"{APP_NAME} {__version__} — офлайн-каталог скинов CS2, трейд-ап калькулятор и учёт инвентаря.",
        epilog=(
            "Примеры:\n"
            "  cs2-skin-tool catalog --search asiimov\n"
            "  cs2-skin-tool tradeup --skin phoenix-ak-47-redline --skin ... (10 раз)\n"
            "  cs2-skin-tool inv add \"AK-47 | Redline\" --qty 2 --buy 8.5\n"
            "  cs2-skin-tool inv export --out report.html"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    sub = parser.add_subparsers(dest="command", required=True, metavar="КОМАНДА")

    p_catalog = sub.add_parser("catalog", help="поиск и фильтрация скинов в каталоге")
    p_catalog.add_argument("--catalog", metavar="FILE", help="путь к JSON-каталогу (по умолчанию встроенный)")
    p_catalog.add_argument("--weapon", help="оружие, например: AK-47")
    p_catalog.add_argument("--rarity", help="редкость, например: Covert")
    p_catalog.add_argument("--collection", help="коллекция, например: The Phoenix Collection")
    p_catalog.add_argument("--search", help="поиск по названию, коллекции или id")
    p_catalog.add_argument("--min-price", type=float, default=None, help="минимальная цена, USD")
    p_catalog.add_argument("--max-price", type=float, default=None, help="максимальная цена, USD")
    p_catalog.add_argument("--sort", choices=["name", "price", "price-desc", "rarity"], default="name", help="сортировка")
    p_catalog.add_argument("--json", action="store_true", help="вывести JSON")
    p_catalog.add_argument("--format", choices=["table", "csv", "html"], help="формат вывода")
    p_catalog.add_argument("--out", metavar="FILE", help="сохранить CSV/HTML в файл")
    p_catalog.set_defaults(func=cmd_catalog)

    p_tradeup = sub.add_parser("tradeup", help="рассчитать трейд-ап контракт из 10 скинов")
    p_tradeup.add_argument("--catalog", metavar="FILE", help="путь к JSON-каталогу (по умолчанию встроенный)")
    p_tradeup.add_argument("--skin", action="append", metavar="ID_ИЛИ_ИМЯ", help="скин-вход (укажите 10 раз)")
    p_tradeup.add_argument("--float", dest="floats", action="append", type=float, metavar="0..1", help="износ входа (10 значений)")
    p_tradeup.add_argument("--cost", dest="costs", action="append", type=float, metavar="USD", help="цена покупки входа (10 значений)")
    p_tradeup.add_argument("--json", action="store_true", help="вывести JSON")
    p_tradeup.set_defaults(func=cmd_tradeup)

    p_inv = sub.add_parser("inv", help="учёт инвентаря скинов")
    inv_sub = p_inv.add_subparsers(dest="inv_command", required=True, metavar="ДЕЙСТВИЕ")

    p_add = inv_sub.add_parser("add", help="добавить скин в инвентарь")
    _add_common_inventory_args(p_add)
    p_add.add_argument("skin", help="название или id скина")
    p_add.add_argument("--qty", type=int, default=1, help="количество (по умолчанию 1)")
    p_add.add_argument("--buy", type=float, default=None, help="цена покупки за штуку (по умолчанию из каталога)")
    p_add.add_argument("--wear", type=float, default=None, help="износ 0..1")
    p_add.add_argument("--note", default="", help="заметка")
    p_add.set_defaults(func=cmd_inv_add)

    p_remove = inv_sub.add_parser("remove", help="списать скин из инвентаря")
    _add_common_inventory_args(p_remove)
    p_remove.add_argument("skin", help="название или id скина")
    p_remove.add_argument("--qty", type=int, default=None, help="сколько списать (по умолчанию все)")
    p_remove.set_defaults(func=cmd_inv_remove)

    p_list = inv_sub.add_parser("list", help="показать инвентарь и прибыль")
    _add_common_inventory_args(p_list)
    p_list.add_argument("--json", action="store_true", help="вывести JSON")
    p_list.set_defaults(func=cmd_inv_list)

    p_export = inv_sub.add_parser("export", help="экспортировать инвентарь в CSV или HTML")
    _add_common_inventory_args(p_export)
    p_export.add_argument("--out", metavar="FILE", required=True, help="куда сохранить отчёт")
    p_export.add_argument("--format", choices=["csv", "html"], help="формат (по умолчанию по расширению)")
    p_export.set_defaults(func=cmd_inv_export)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (CatalogError, TradeUpError, InventoryError, OSError, ValueError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
