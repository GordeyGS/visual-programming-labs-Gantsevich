"""Экспорт четырёх баз lab7-gantsevich-* из Notion в Markdown (через Notion API).

Запуск: python3 export_markdown.py  ->  ../exports/lab7-gantsevich.md
Токен и ID берутся из .env и created_ids.json (см. build_workspace.py).
"""

import json

import build_workspace as b

ORDER = ["games", "members", "sessions", "rentals"]


def query_all(db_id):
    rows, cursor = [], None
    while True:
        body = {"page_size": 100}
        if cursor:
            body["start_cursor"] = cursor
        resp = b.call("POST", f"/databases/{db_id}/query", body)
        rows += resp["results"]
        if not resp.get("has_more"):
            return rows
        cursor = resp["next_cursor"]


def value(prop, titles):
    t = prop["type"]
    v = prop[t]
    if t in ("title", "rich_text"):
        return "".join(x["plain_text"] for x in v)
    if t == "select":
        return v["name"] if v else ""
    if t == "multi_select":
        return ", ".join(x["name"] for x in v)
    if t == "date":
        return v["start"] if v else ""
    if t == "checkbox":
        return "✅" if v else "☐"
    if t == "number":
        return "" if v is None else f"{v:g}"
    if t == "relation":
        return ", ".join(titles.get(x["id"], "?") for x in v)
    if t == "formula":
        inner = v[v["type"]]
        return inner["start"] if isinstance(inner, dict) else ("" if inner is None else str(inner))
    if t == "rollup":
        return "" if v.get("number") is None else f"{v['number']:g}"
    return ""


def main():
    ids = json.loads(b.IDS_FILE.read_text())
    data, titles = {}, {}
    for key in ORDER:
        rows = query_all(ids[key])
        data[key] = rows
        for r in rows:
            for p in r["properties"].values():
                if p["type"] == "title":
                    titles[r["id"]] = "".join(x["plain_text"] for x in p["title"])
    out = ["# Gantsevich's Workspace", "",
           "Экспорт страницы `lab7-gantsevich-notion` (Notion API). "
           "Гордей Ганцевич (Gantsevich), СДП-ИИ-241.", ""]
    for key in ORDER:
        db = b.call("GET", f"/databases/{ids[key]}")
        cols = list(db["properties"])
        title_col = next(c for c in cols if db["properties"][c]["type"] == "title")
        cols = [title_col] + sorted(c for c in cols if c != title_col)
        out += [f"## {db['title'][0]['plain_text']} ({len(data[key])} записей)", "",
                "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
        rows = sorted(data[key], key=lambda r: titles[r["id"]])
        for r in rows:
            cells = [value(r["properties"][c], titles).replace("|", "/") for c in cols]
            out.append("| " + " | ".join(cells) + " |")
        out.append("")
    path = b.EXPORTS / f"lab7-{b.SURNAME}.md"
    path.write_text("\n".join(out), encoding="utf-8")
    print(f"Сохранено: {path}")


if __name__ == "__main__":
    main()
