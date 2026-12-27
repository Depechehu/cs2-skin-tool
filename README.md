# CS2 Skin Tool

[![tests](https://github.com/Depechehu/cs2-skin-tool/actions/workflows/tests.yml/badge.svg)](https://github.com/Depechehu/cs2-skin-tool/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Офлайн-инструмент командной строки для фанатов Counter-Strike 2: **каталог скинов**, **калькулятор трейд-ап контрактов** и **учёт инвентаря** с экспортом в CSV и HTML.

> **Это не чит и не скинченджер.** Программа не читает память игры, ничего не внедряет, не меняет файлы CS2 и не взаимодействует с игрой. Она не связана с Valve. Встроенный каталог — **демонстрационный**: названия, редкости и цены приблизительные и не являются котировками Steam Market. Для реальных расчётов подключите собственный JSON-каталог.

## Возможности

- **Каталог** — 85 демонстрационных скинов (8 коллекций, редкости Mil-Spec → Covert), фильтры по оружию, редкости, коллекции, поиск, диапазон цен, сортировка; вывод таблицей, JSON, CSV или HTML.
- **Трейд-ап калькулятор** — 10 скинов одной редкости → распределение вероятностей исходов, ожидаемая стоимость, прибыль и ROI; поддержка float (износа) и собственных цен покупки.
- **Инвентарь** — добавление и списание скинов, расчёт вложений, текущей стоимости и прибыли, хранение в JSON.
- **Отчёты** — CSV (UTF-8 с BOM, разделитель `;` — открывается в русском Excel) и автономный HTML с тёмной темой.
- **Свой каталог** — `--catalog path/to/catalog.json`.
- **42+ автотеста** (pytest) и CI в GitHub Actions.

## Быстрый старт

### Готовый EXE (Windows 10/11, x64)

Скачайте `cs2-skin-tool.exe` со страницы релиза:

<https://github.com/Depechehu/cs2-skin-tool/releases/tag/v1.0.0>

Проверка контрольной суммы (PowerShell):

```powershell
Get-FileHash -Algorithm SHA256 .\cs2-skin-tool.exe
Get-Content .\cs2-skin-tool.exe.sha256
```

### Из исходников

Нужен Python 3.10+ (зависимостей для работы нет — только стандартная библиотека).

```powershell
python -m cs2_skin_tool --version
python -m cs2_skin_tool --help
```

Либо установить пакет:

```powershell
python -m pip install .
cs2-skin-tool --version
```

## Примеры

### Каталог

```powershell
# Поиск по названию
cs2-skin-tool catalog --search asiimov

# Все Covert-скины, сначала дорогие
cs2-skin-tool catalog --rarity Covert --sort price-desc

# Скины AWP до $10 и сохранить отчёт в HTML
cs2-skin-tool catalog --weapon AWP --max-price 10 --out catalog.html
```

### Трейд-ап калькулятор

Передайте ровно 10 скинов одной редкости — по `--skin` на каждый (id или название):

```powershell
cs2-skin-tool tradeup `
  --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline `
  --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline `
  --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline `
  --skin phoenix-ak-47-redline
```

Дополнительно:

- `--float 0.15` (10 значений) — средний float и прогноз float для каждого исхода;
- `--cost 5.0` (10 значений) — свои цены покупки;
- `--json` — машиночитаемый вывод.

Как считается (механика трейд-апа CS2):

- каждый входной скин с шансом 1/10 определяет коллекцию исхода; если в коллекции несколько скинов следующего уровня редкости, вероятность делится поровну;
- ожидаемая стоимость = сумма (вероятность × цена) по всем исходам;
- прибыль = ожидаемая стоимость − суммарная цена покупки; ROI = прибыль / цена покупки × 100%;
- прогноз float исхода = средний float входов × (max_float − min_float) + min_float.

### Инвентарь

```powershell
# Добавить скин (цена по умолчанию — из каталога)
cs2-skin-tool inv add "AK-47 | Redline" --qty 2 --buy 8.5 --wear 0.1842 --note "куплено на маркете"

# Показать инвентарь и прибыль
cs2-skin-tool inv list

# Списать 1 шт. или весь скин
cs2-skin-tool inv remove "AK-47 | Redline" --qty 1
cs2-skin-tool inv remove "AK-47 | Redline"

# Экспорт отчёта
cs2-skin-tool inv export --out report.html
cs2-skin-tool inv export --out report.csv
```

Файл инвентаря по умолчанию: `%APPDATA%\cs2-skin-tool\inventory.json` (Linux/macOS — `~/.local/share/cs2-skin-tool/inventory.json`). Каталог можно переопределить переменной окружения `CS2_SKIN_TOOL_HOME`, а также параметром `--file` у любой команды `inv`.

## Свой каталог

```json
{
  "schema": 1,
  "currency": "USD",
  "skins": [
    {
      "id": "my-collection-ak-47-redline",
      "weapon": "AK-47",
      "name": "Redline",
      "collection": "My Collection",
      "rarity": "Classified",
      "min_float": 0.10,
      "max_float": 0.70,
      "price_usd": 8.50
    }
  ]
}
```

Поддерживаемые редкости: `Consumer`, `Industrial`, `Mil-Spec`, `Restricted`, `Classified`, `Covert`, `Exceedingly Rare`. Поле `id` необязательно — если его нет, оно строится из коллекции, оружия и названия. Для трейд-апа из коллекции должен существовать следующий уровень редкости, иначе расчёт вернёт понятную ошибку.

```powershell
cs2-skin-tool catalog --catalog my-catalog.json --search redline
```

## Структура проекта

```
cs2_skin_tool/
├── catalog.py        загрузка и фильтрация каталога
├── tradeup.py        расчёт трейд-ап контракта
├── inventory.py      учёт инвентаря и прибыли
├── reports.py        экспорт CSV и HTML
├── cli.py            командный интерфейс
├── utils.py          форматирование и слаги
├── __main__.py       точка входа (python -m cs2_skin_tool и EXE)
└── data/skins.json   демонстрационный каталог (85 скинов)
tests/                44 теста pytest
scripts/build_exe.ps1 сборка EXE через PyInstaller
.github/workflows/tests.yml  CI-матрица Python 3.10 / 3.12 / 3.13
```

## Разработка и тесты

```powershell
python -m pip install pytest
python -m pytest -q

# Сборка автономного EXE (Windows)
.\scripts\build_exe.ps1
```

Сборка кладёт `dist\cs2-skin-tool.exe` и `dist\cs2-skin-tool.exe.sha256`.

## Лицензия и оговорки

- Лицензия: [MIT](LICENSE).
- Проект не аффилирован с Valve Corporation. Counter-Strike — товарный знак Valve.
- Встроенные цены и редкости — учебно-демонстрационные; перед реальными операциями сверяйтесь с актуальными данными Steam Market.
- Инструмент ничего не меняет в игре и не является читом или способом получить игровые предметы.
