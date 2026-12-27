<div align="center">
  <img src="assets/banner.svg" alt="CS2 Skin Tool — офлайн-каталог скинов CS2, трейд-ап калькулятор и учёт инвентаря" width="100%">
</div>

<p align="center">
  <a href="https://github.com/Depechehu/cs2-skin-tool/releases/tag/v1.0.0"><b>Релиз v1.0.0</b></a> ·
  <a href="https://github.com/Depechehu/cs2-skin-tool/releases/download/v1.0.0/cs2-skin-tool.exe">Скачать cs2-skin-tool.exe</a> ·
  <a href="https://github.com/Depechehu/cs2-skin-tool/releases/download/v1.0.0/cs2-skin-tool.exe.sha256">SHA-256</a> ·
  <a href="https://github.com/Depechehu/cs2-skin-tool">Исходники</a> ·
  <a href="CHANGELOG.md">CHANGELOG</a> ·
  <a href="LICENSE">Лицензия MIT</a>
</p>

Офлайн-инструмент командной строки для фанатов Counter-Strike 2: **каталог скинов**, **калькулятор трейд-ап контрактов** и **учёт инвентаря** с экспортом в CSV и HTML.

> **Это не чит и не скинченджер.** Программа не читает память игры, ничего не внедряет, не меняет файлы CS2 и не взаимодействует с игрой. Она не связана с Valve. Встроенный каталог — **демонстрационный**: названия, редкости и цены приблизительные и не являются котировками Steam Market. Для реальных расчётов подключите собственный JSON-каталог.

## Возможности

- **Каталог** — 85 демонстрационных скинов (8 коллекций, редкости Mil-Spec → Covert), фильтры по оружию, редкости, коллекции, поиск, диапазон цен, сортировка; вывод таблицей, JSON, CSV или HTML.
- **Трейд-ап калькулятор** — 10 скинов одной редкости → распределение вероятностей исходов, ожидаемая стоимость, прибыль и ROI; поддержка float (износа) и собственных цен покупки.
- **Инвентарь** — добавление и списание скинов, расчёт вложений, текущей стоимости и прибыли, хранение в JSON.
- **Отчёты** — CSV (UTF-8 с BOM, разделитель `;` — открывается в русском Excel) и автономный HTML с тёмной темой.
- **Свой каталог** — `--catalog path/to/catalog.json` для любой команды.
- **44 автотеста** (pytest) и CI в GitHub Actions.

## Быстрый старт

### Готовый EXE (Windows 10/11, x64)

Скачайте `cs2-skin-tool.exe` со страницы релиза:

- [Релиз v1.0.0](https://github.com/Depechehu/cs2-skin-tool/releases/tag/v1.0.0)
- [cs2-skin-tool.exe](https://github.com/Depechehu/cs2-skin-tool/releases/download/v1.0.0/cs2-skin-tool.exe) — 10 249 939 байт
- [cs2-skin-tool.exe.sha256](https://github.com/Depechehu/cs2-skin-tool/releases/download/v1.0.0/cs2-skin-tool.exe.sha256) — SHA-256 `a57e7d5dcffbd5c6ed715e5ca43bb5a1e1a9b5bf169c67fb354141238a381831`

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

## Примеры CLI

### Каталог

```powershell
# Поиск по названию
cs2-skin-tool catalog --search asiimov

# Все Covert-скины, сначала дорогие
cs2-skin-tool catalog --rarity Covert --sort price-desc

# Скины AWP до $10
cs2-skin-tool catalog --weapon AWP --max-price 10

# Фильтр по коллекции и цене
cs2-skin-tool catalog --collection "The Phoenix Collection" --min-price 1 --max-price 50

# Машиночитаемый вывод
cs2-skin-tool catalog --rarity Covert --json

# Экспорт в CSV (формат определяется по расширению .csv)
cs2-skin-tool catalog --rarity Covert --out catalog-covert.csv

# Экспорт в HTML-отчёт
cs2-skin-tool catalog --weapon AWP --out catalog-awp.html

# Экспорт с явным указанием формата
cs2-skin-tool catalog --search redline --format csv --out redlines.csv
cs2-skin-tool catalog --search redline --format html --out redlines.html
```

### Трейд-ап калькулятор

Передайте ровно 10 скинов одной редкости — по `--skin` на каждый (id или название).

```powershell
# 10 одинаковых входов Classified → возможный Covert
cs2-skin-tool tradeup --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline

# Смешанный контракт: 7 × AK-47 Redline + 3 × Glock-18 Water Elemental
cs2-skin-tool tradeup --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-glock-18-water-elemental --skin phoenix-glock-18-water-elemental --skin phoenix-glock-18-water-elemental

# Свой float (10 значений) и свои цены покупки (10 значений)
cs2-skin-tool tradeup --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --float 0.15 --float 0.15 --float 0.15 --float 0.15 --float 0.15 --float 0.15 --float 0.15 --float 0.15 --float 0.15 --float 0.15 --cost 6.0 --cost 6.0 --cost 6.0 --cost 6.0 --cost 6.0 --cost 6.0 --cost 6.0 --cost 6.0 --cost 6.0 --cost 6.0

# JSON для скриптов
cs2-skin-tool tradeup --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --skin phoenix-ak-47-redline --json

# Трейд-ап по своему каталогу
cs2-skin-tool tradeup --catalog examples/custom-catalog.json --skin demo-ak-47-mil --skin demo-ak-47-mil --skin demo-ak-47-mil --skin demo-ak-47-mil --skin demo-ak-47-mil --skin demo-ak-47-mil --skin demo-ak-47-mil --skin demo-ak-47-mil --skin demo-ak-47-mil --skin demo-ak-47-mil
```

Как считается (механика трейд-апа CS2):

- каждый входной скин с шансом 1/10 определяет коллекцию исхода; если в коллекции несколько скинов следующего уровня редкости, вероятность делится поровну;
- ожидаемая стоимость = сумма (вероятность × цена) по всем исходам;
- прибыль = ожидаемая стоимость − суммарная цена покупки; ROI = прибыль / цена покупки × 100%;
- прогноз float исхода = средний float входов × (max_float − min_float) + min_float.

### Инвентарь

```powershell
# Добавить скин (цена покупки по умолчанию — из каталога)
cs2-skin-tool inv add "AK-47 | Redline" --qty 2 --buy 8.5 --wear 0.1842 --note "куплено на маркете"

# Добавить скин по цене из каталога (без --buy)
cs2-skin-tool inv add "AWP | Asiimov" --qty 1

# Показать инвентарь и прибыль
cs2-skin-tool inv list

# То же в JSON
cs2-skin-tool inv list --json

# Списать 1 шт. или весь скин
cs2-skin-tool inv remove "AK-47 | Redline" --qty 1
cs2-skin-tool inv remove "AK-47 | Redline"

# Экспорт отчёта в HTML
cs2-skin-tool inv export --out report.html

# Экспорт отчёта в CSV (открывается в Excel)
cs2-skin-tool inv export --out report.csv

# Экспорт с явным форматом
cs2-skin-tool inv export --format csv --out report.csv
cs2-skin-tool inv export --format html --out report.html

# Свой файл инвентаря и свой каталог
cs2-skin-tool inv add "AK-47 | Redline" --qty 1 --buy 7.0 --catalog examples/custom-catalog.json --file .\demo-inventory.json
cs2-skin-tool inv list --catalog examples/custom-catalog.json --file .\demo-inventory.json
cs2-skin-tool inv export --out demo-inventory.html --catalog examples/custom-catalog.json --file .\demo-inventory.json
```

Файл инвентаря по умолчанию: `%APPDATA%\cs2-skin-tool\inventory.json` (Linux/macOS — `~/.local/share/cs2-skin-tool/inventory.json`). Каталог можно переопределить переменной окружения `CS2_SKIN_TOOL_HOME`, а также параметром `--file` у любой команды `inv`.

## Свой каталог

Встроенный каталог — демонстрационный. Свой можно передать через `--catalog` в любую команду: `catalog`, `tradeup`, `inv add`, `inv list`, `inv remove`, `inv export`. Полный пример лежит в [`examples/custom-catalog.json`](examples/custom-catalog.json).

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
# Поиск по своему каталогу
cs2-skin-tool catalog --catalog examples/custom-catalog.json --search redline

# CSV и HTML по своему каталогу
cs2-skin-tool catalog --catalog examples/custom-catalog.json --out custom-catalog.csv
cs2-skin-tool catalog --catalog examples/custom-catalog.json --out custom-catalog.html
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
assets/banner.svg     баннер для README
examples/             пример своего каталога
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

[Статус CI](https://github.com/Depechehu/cs2-skin-tool/actions/workflows/tests.yml) — workflow `tests`.

## Лицензия и оговорки

- Лицензия: [MIT](LICENSE).
- Проект не аффилирован с Valve Corporation. Counter-Strike — товарный знак Valve.
- Встроенные цены и редкости — учебно-демонстрационные; перед реальными операциями сверяйтесь с актуальными данными Steam Market.
- Инструмент ничего не меняет в игре и не является читом или способом получить игровые предметы.
