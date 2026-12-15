"""Сборка рабочего пространства lab7-gantsevich-notion через Notion API.

Создаёт на странице NOTION_PAGE_ID:
  * заголовок "Gantsevich's Workspace" и описание;
  * 4 базы данных: games, members, sessions, rentals;
  * двусторонние связи Relation, формулы и Rollup;
  * не менее 10 записей в каждой базе.

Кнопки (Button) и представления (Board, Calendar) Notion API создавать
не умеет — они настраиваются вручную (см. docs/report.md).

Запуск:
    export NOTION_TOKEN=ntn_...
    export NOTION_PAGE_ID=<id страницы>
    python3 build_workspace.py            # создать всё в Notion
    python3 build_workspace.py --dry-run  # без сети: схема + CSV в ../exports
    python3 build_workspace.py --read     # прочитать записи проката (GET/POST query)

Используется только стандартная библиотека Python.
"""

import csv
import json
import os
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"
SURNAME = "gantsevich"
EXPORTS = Path(__file__).resolve().parent.parent / "exports"
IDS_FILE = Path(__file__).resolve().parent / "created_ids.json"
ENV_FILE = Path(__file__).resolve().parent / ".env"
# python.org-сборки Python на macOS не видят системные сертификаты
SSL_CTX = ssl.create_default_context(
    cafile="/etc/ssl/cert.pem" if os.path.exists("/etc/ssl/cert.pem") else None)

# Переменные из .env (NOTION_TOKEN=..., NOTION_PAGE_ID=...), файл в .gitignore
if ENV_FILE.exists():
    for _line in ENV_FILE.read_text().splitlines():
        if "=" in _line and not _line.lstrip().startswith("#"):
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip().strip('"'))

# --------------------------------------------------------------------------
# Данные
# --------------------------------------------------------------------------

GAMES = [
    # название, жанр, мин, макс, минут, сложность, дата покупки
    ("Каркассон", "Стратегия", 2, 5, 40, "Лёгкая", "2025-09-10"),
    ("Колонизаторы", "Стратегия", 3, 4, 90, "Средняя", "2025-09-10"),
    ("Диксит", "Вечеринка", 3, 8, 30, "Лёгкая", "2025-10-02"),
    ("Кодовые имена", "Вечеринка", 4, 8, 20, "Лёгкая", "2025-10-02"),
    ("Пандемия", "Кооператив", 2, 4, 45, "Средняя", "2025-11-15"),
    ("Остров духов", "Кооператив", 1, 4, 120, "Сложная", "2026-02-01"),
    ("Терраформирование Марса", "Стратегия", 1, 5, 120, "Сложная", "2026-02-01"),
    ("Билет на поезд", "Семейная", 2, 5, 60, "Лёгкая", "2026-03-12"),
    ("Мафия", "Вечеринка", 6, 12, 40, "Лёгкая", "2026-03-12"),
    ("Крылья", "Стратегия", 1, 5, 70, "Средняя", "2026-05-20"),
    ("Подземелья и пёсики", "Ролевая", 3, 6, 150, "Средняя", "2026-09-01"),
    ("Эволюция", "Семейная", 2, 6, 50, "Средняя", "2026-09-01"),
]

MEMBERS = [
    # имя, курс, факультет, дата вступления, любимые жанры
    ("Вера Сосновская", 2, "ФМиИТ", "2025-09-15", ["Вечеринка", "Семейная"]),
    ("Пётр Ольховик", 2, "ФМиИТ", "2025-09-15", ["Стратегия"]),
    ("Мира Лесницкая", 2, "ФМиИТ", "2025-10-01", ["Кооператив", "Вечеринка"]),
    ("Тимур Белозор", 3, "Физтех", "2025-10-01", ["Стратегия", "Кооператив"]),
    ("Глеб Ярошевич", 2, "ФМиИТ", "2025-11-20", ["Ролевая"]),
    ("Лев Камышин", 1, "Юрфак", "2026-09-10", ["Вечеринка"]),
    ("Ника Вербицкая", 2, "ФМиИТ", "2026-01-25", ["Семейная", "Кооператив"]),
    ("Остап Дубравин", 4, "Физтех", "2025-09-15", ["Стратегия", "Ролевая"]),
    ("Злата Ручьёва", 3, "Филфак", "2026-02-14", ["Вечеринка"]),
    ("Марк Осокин", 1, "ФМиИТ", "2026-09-10", ["Стратегия", "Семейная"]),
    ("Савва Липницкий", 2, "Истфак", "2026-04-03", ["Кооператив"]),
]

SESSIONS = [
    # название, дата, игра, участники (индексы MEMBERS), статус, часов
    ("Открытие сезона", "2026-09-12", "Каркассон", [0, 1, 2, 3], "Проведён", 3),
    ("Вечер вечеринок", "2026-09-26", "Кодовые имена", [0, 2, 5, 8, 9], "Проведён", 2),
    ("Спасаем мир", "2026-10-03", "Пандемия", [2, 3, 6, 10], "Проведён", 2.5),
    ("Марсианский марафон", "2026-10-17", "Терраформирование Марса", [1, 3, 7], "Проведён", 4),
    ("Хэллоуин: Мафия", "2026-10-31", "Мафия", [0, 2, 4, 5, 8, 9, 10], "Проведён", 3),
    ("Турнир по Колонизаторам", "2026-11-07", "Колонизаторы", [1, 3, 7, 9], "Проведён", 3.5),
    ("Ролевой вечер", "2026-11-21", "Подземелья и пёсики", [4, 7, 8], "Отменён", 0),
    ("Птичий вечер", "2026-11-28", "Крылья", [1, 6, 9], "Проведён", 2),
    ("Кооператив перед сессией", "2026-12-12", "Остров духов", [3, 6, 10], "Проведён", 3),
    ("Новогодний Диксит", "2026-12-19", "Диксит", [0, 2, 5, 6, 8], "Запланирован", 2),
    ("Семейный вечер", "2026-12-26", "Билет на поезд", [5, 6, 9, 10], "Запланирован", 2),
]

RENTALS = [
    # код, игра, участник, выдано, срок (дней), возвращено
    ("R-001", "Каркассон", 0, "2026-09-14", 7, True),
    ("R-002", "Пандемия", 2, "2026-10-05", 14, True),
    ("R-003", "Диксит", 8, "2026-10-20", 7, True),
    ("R-004", "Колонизаторы", 1, "2026-11-09", 7, True),
    ("R-005", "Эволюция", 6, "2026-11-20", 14, True),
    ("R-006", "Терраформирование Марса", 7, "2026-11-25", 14, False),
    ("R-007", "Мафия", 5, "2026-12-01", 7, False),
    ("R-008", "Крылья", 9, "2026-12-03", 21, False),
    ("R-009", "Билет на поезд", 10, "2026-12-08", 14, False),
    ("R-010", "Кодовые имена", 0, "2026-12-10", 7, False),
    ("R-011", "Подземелья и пёсики", 4, "2026-12-13", 14, False),
]

# --------------------------------------------------------------------------
# Схема (Notion API, версия 2022-06-28)
# --------------------------------------------------------------------------


def sel(*names):
    return {"options": [{"name": n} for n in names]}


GENRES = ("Стратегия", "Вечеринка", "Кооператив", "Семейная", "Ролевая")

GAMES_PROPS = {
    "Название": {"title": {}},
    "Жанр": {"select": sel(*GENRES)},
    "Игроков мин": {"number": {"format": "number"}},
    "Игроков макс": {"number": {"format": "number"}},
    "Время партии, мин": {"number": {"format": "number"}},
    "Сложность": {"select": sel("Лёгкая", "Средняя", "Сложная")},
    "Дата покупки": {"date": {}},
    "Формат": {"formula": {"expression":
        'format(prop("Игроков мин")) + "–" + format(prop("Игроков макс")) + " игр., ~" '
        '+ format(prop("Время партии, мин")) + " мин"'}},
}

MEMBERS_PROPS = {
    "Имя": {"title": {}},
    "Курс": {"number": {"format": "number"}},
    "Факультет": {"select": sel("ФМиИТ", "Физтех", "Юрфак", "Филфак", "Истфак")},
    "Дата вступления": {"date": {}},
    "Любимые жанры": {"multi_select": sel(*GENRES)},
    "Стаж в клубе, дн.": {"formula": {"expression":
        'dateBetween(now(), prop("Дата вступления"), "days")'}},
}

SESSIONS_PROPS = {
    "Название": {"title": {}},
    "Дата": {"date": {}},
    "Статус": {"select": sel("Запланирован", "Проведён", "Отменён")},
    "Длительность, ч": {"number": {"format": "number"}},
    # Relation добавляются после создания баз games/members
}

RENTALS_PROPS = {
    "Код": {"title": {}},
    "Выдано": {"date": {}},
    "Срок, дней": {"number": {"format": "number"}},
    "Возвращено": {"checkbox": {}},
    "Вернуть до": {"formula": {"expression":
        'dateAdd(prop("Выдано"), prop("Срок, дней"), "days")'}},
    # Сложная формула: if + даты + конкатенация
    "Статус возврата": {"formula": {"expression":
        'if(prop("Возвращено"), "✅ Возвращена", '
        'if(now() > prop("Вернуть до"), '
        '"🔴 Просрочено на " + format(dateBetween(now(), prop("Вернуть до"), "days")) + " дн.", '
        '"🟡 На руках, осталось " + format(dateBetween(prop("Вернуть до"), now(), "days")) + " дн."))'}},
}

# имя relation в базе -> (целевая база, имя синхронного свойства в целевой базе)
RELATIONS = {
    "sessions": {
        "Игра": ("games", "Игровые вечера"),
        "Участники": ("members", "Посещённые вечера"),
    },
    "rentals": {
        "Игра": ("games", "Прокаты"),
        "Участник": ("members", "Прокаты"),
    },
}

# Rollup (Ачивка: Rollup) — добавляются после создания связей
ROLLUPS = {
    "games": {
        "Сыграно вечеров": ("Игровые вечера", "Название", "count"),
        "Часов сыграно": ("Игровые вечера", "Длительность, ч", "sum"),
        "Выдач в прокат": ("Прокаты", "Код", "count"),
    },
    "members": {
        "Вечеров посещено": ("Посещённые вечера", "Название", "count"),
        "Всего прокатов": ("Прокаты", "Код", "count"),
    },
}

DB_TITLES = {
    "games": ("🎲", f"lab7-{SURNAME}-games", GAMES_PROPS),
    "members": ("🧑‍🎓", f"lab7-{SURNAME}-members", MEMBERS_PROPS),
    "sessions": ("📅", f"lab7-{SURNAME}-sessions", SESSIONS_PROPS),
    "rentals": ("📦", f"lab7-{SURNAME}-rentals", RENTALS_PROPS),
}

# --------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------


def call(method, path, body=None):
    token = os.environ.get("NOTION_TOKEN")
    if not token:
        sys.exit("Не задан NOTION_TOKEN")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": f"Bearer {token}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    })
    try:
        with urllib.request.urlopen(req, context=SSL_CTX) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} {path} -> {e.code}: {e.read().decode()}")


def rich(text):
    return [{"type": "text", "text": {"content": text}}]


# --------------------------------------------------------------------------
# Сборка
# --------------------------------------------------------------------------


def add_header(page_id):
    blocks = [
        {"heading_1": {"rich_text": rich("Gantsevich's Workspace")}},
        {"paragraph": {"rich_text": rich(
            "Лабораторная работа №7 (Notion). Гордей Ганцевич (Gantsevich), группа СДП-ИИ-241. "
            "Студенческий клуб настольных игр «Мипл»: каталог игр, участники, игровые вечера и прокат.")}},
        {"divider": {}},
    ]
    call("PATCH", f"/blocks/{page_id}/children", {"children": blocks})


def create_db(page_id, key):
    icon, title, props = DB_TITLES[key]
    db = call("POST", "/databases", {
        "parent": {"type": "page_id", "page_id": page_id},
        "icon": {"type": "emoji", "emoji": icon},
        "title": rich(title),
        "is_inline": True,
        "properties": props,
    })
    print(f"  создана база {title}: {db['id']}")
    return db["id"]


def create_relations(ids):
    for src, rels in RELATIONS.items():
        for name, (target, synced_name) in rels.items():
            resp = call("PATCH", f"/databases/{ids[src]}", {"properties": {name: {
                "relation": {"database_id": ids[target], "type": "dual_property", "dual_property": {}}}}})
            auto_name = resp["properties"][name]["relation"]["dual_property"]["synced_property_name"]
            # переименовываем автоматически созданное обратное свойство
            call("PATCH", f"/databases/{ids[target]}", {"properties": {auto_name: {"name": synced_name}}})
            print(f"  relation {src}.{name} <-> {target}.{synced_name}")


def create_rollups(ids):
    for db, rollups in ROLLUPS.items():
        props = {name: {"rollup": {"relation_property_name": rel, "rollup_property_name": target_prop,
                                   "function": fn}}
                 for name, (rel, target_prop, fn) in rollups.items()}
        call("PATCH", f"/databases/{ids[db]}", {"properties": props})
        print(f"  rollup в {db}: {', '.join(rollups)}")


def page(db_id, props):
    return call("POST", "/pages", {"parent": {"database_id": db_id}, "properties": props})["id"]


def fill(ids):
    game_ids, member_ids = {}, []
    for name, genre, mn, mx, minutes, level, bought in GAMES:
        game_ids[name] = page(ids["games"], {
            "Название": {"title": rich(name)},
            "Жанр": {"select": {"name": genre}},
            "Игроков мин": {"number": mn},
            "Игроков макс": {"number": mx},
            "Время партии, мин": {"number": minutes},
            "Сложность": {"select": {"name": level}},
            "Дата покупки": {"date": {"start": bought}},
        })
    print(f"  игр: {len(game_ids)}")
    for name, course, faculty, joined, genres in MEMBERS:
        member_ids.append(page(ids["members"], {
            "Имя": {"title": rich(name)},
            "Курс": {"number": course},
            "Факультет": {"select": {"name": faculty}},
            "Дата вступления": {"date": {"start": joined}},
            "Любимые жанры": {"multi_select": [{"name": g} for g in genres]},
        }))
    print(f"  участников: {len(member_ids)}")
    for title, date, game, people, status, hours in SESSIONS:
        page(ids["sessions"], {
            "Название": {"title": rich(title)},
            "Дата": {"date": {"start": date}},
            "Игра": {"relation": [{"id": game_ids[game]}]},
            "Участники": {"relation": [{"id": member_ids[i]} for i in people]},
            "Статус": {"select": {"name": status}},
            "Длительность, ч": {"number": hours},
        })
    print(f"  вечеров: {len(SESSIONS)}")
    for code, game, member, issued, days, returned in RENTALS:
        page(ids["rentals"], {
            "Код": {"title": rich(code)},
            "Игра": {"relation": [{"id": game_ids[game]}]},
            "Участник": {"relation": [{"id": member_ids[member]}]},
            "Выдано": {"date": {"start": issued}},
            "Срок, дней": {"number": days},
            "Возвращено": {"checkbox": returned},
        })
    print(f"  прокатов: {len(RENTALS)}")


def build():
    page_id = os.environ.get("NOTION_PAGE_ID")
    if not page_id:
        sys.exit("Не задан NOTION_PAGE_ID")
    print("1. Заголовок страницы")
    add_header(page_id)
    print("2. Базы данных")
    ids = {key: create_db(page_id, key) for key in ("games", "members", "sessions", "rentals")}
    IDS_FILE.write_text(json.dumps(ids, indent=2))
    print("3. Связи Relation")
    create_relations(ids)
    print("4. Rollup")
    create_rollups(ids)
    print("5. Наполнение данными")
    fill(ids)
    print(f"Готово. ID баз сохранены в {IDS_FILE.name}")


def read_rentals():
    """Ачивка Notion API: запрос на чтение (POST /databases/{id}/query)."""
    ids = json.loads(IDS_FILE.read_text())
    resp = call("POST", f"/databases/{ids['rentals']}/query", {
        "filter": {"property": "Возвращено", "checkbox": {"equals": False}},
        "sorts": [{"property": "Выдано", "direction": "ascending"}],
    })
    print(f"Игры на руках: {len(resp['results'])}")
    for row in resp["results"]:
        p = row["properties"]
        code = p["Код"]["title"][0]["plain_text"]
        status = p["Статус возврата"]["formula"]["string"]
        due = p["Вернуть до"]["formula"]["date"]["start"]
        print(f"  {code}: вернуть до {due} — {status}")


# --------------------------------------------------------------------------
# Без сети: схема и CSV
# --------------------------------------------------------------------------


def dry_run():
    for key, (icon, title, props) in DB_TITLES.items():
        print(f"{icon} {title}")
        for name, spec in props.items():
            print(f"    {name}: {next(iter(spec))}")
        for name, (target, synced) in RELATIONS.get(key, {}).items():
            print(f"    {name}: relation -> {DB_TITLES[target][1]} (обратное: {synced})")
        for name, (rel, tp, fn) in ROLLUPS.get(key, {}).items():
            print(f"    {name}: rollup {fn}({rel}.{tp})")
    EXPORTS.mkdir(exist_ok=True)
    names = [m[0] for m in MEMBERS]

    def write(fname, header, rows):
        with open(EXPORTS / fname, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)

    write(f"lab7-{SURNAME}-games.csv",
          ["Название", "Жанр", "Игроков мин", "Игроков макс", "Время партии, мин", "Сложность", "Дата покупки"],
          GAMES)
    write(f"lab7-{SURNAME}-members.csv",
          ["Имя", "Курс", "Факультет", "Дата вступления", "Любимые жанры"],
          [(*m[:4], ", ".join(m[4])) for m in MEMBERS])
    write(f"lab7-{SURNAME}-sessions.csv",
          ["Название", "Дата", "Игра", "Участники", "Статус", "Длительность, ч"],
          [(t, d, g, ", ".join(names[i] for i in p), s, h) for t, d, g, p, s, h in SESSIONS])
    write(f"lab7-{SURNAME}-rentals.csv",
          ["Код", "Игра", "Участник", "Выдано", "Срок, дней", "Возвращено"],
          [(c, g, names[m], d, n, "Yes" if r else "No") for c, g, m, d, n, r in RENTALS])
    print(f"CSV сохранены в {EXPORTS}")


if __name__ == "__main__":
    if "--dry-run" in sys.argv:
        dry_run()
    elif "--read" in sys.argv:
        read_rentals()
    else:
        build()
