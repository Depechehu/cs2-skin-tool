"""Небольшие вспомогательные функции форматирования и слагов."""

from __future__ import annotations

import re
import unicodedata


def slugify(text: str) -> str:
    """Возвращает ASCII-слаг для идентификаторов скинов."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")


def format_usd(value: float) -> str:
    """Формат суммы в долларах: $1,234.56."""
    return f"${value:,.2f}"


def format_percent(value: float | None) -> str:
    """Формат процентов со знаком; None превращается в «—»."""
    if value is None:
        return "—"
    return f"{value:+.2f}%"
