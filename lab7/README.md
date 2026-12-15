# Лабораторная работа №7 — Notion

Рабочее пространство Notion **«Gantsevich's Workspace»** для студенческого клуба настольных игр «Мипл»: каталог игр, участники клуба, игровые вечера и прокат игр домой.

## Проект

- главная страница: `lab7-gantsevich-notion` (заголовок `Gantsevich's Workspace`);
- студент: Гордей Ганцевич (`Gantsevich`), группа СДП-ИИ-241;
- базы данных: `lab7-gantsevich-games`, `lab7-gantsevich-members`, `lab7-gantsevich-sessions`, `lab7-gantsevich-rentals`;
- связи Relation: 4 двусторонние связи;
- формулы, Rollup, кнопка «Вернуть игру»;
- опубликованная страница: https://necessary-sprite-88a.notion.site/lab7-gantsevich-notion-4373c539562d80719ef4efef1411a15e

## Состав

- `docs/report.md` — отчёт: промпт, ответ ИИ, исправления, настройки, ачивки, выводы;
- `notion_api/export_markdown.py` — выгрузка баз в `exports/lab7-gantsevich.md`;
- `notion_api/build_workspace.py` — скрипт, который через Notion API создаёт все базы, связи, формулы, Rollup и наполняет их данными;
- `exports/` — CSV-выгрузки баз и Markdown-экспорт страницы;
- `screenshots/` — скриншоты экранов и настроек Notion;
- `DEFENSE.md` — памятка к защите.

## Быстрый запуск сборки через API

```bash
cd lab7/notion_api
export NOTION_TOKEN="ntn_..."          # токен внутренней интеграции
export NOTION_PAGE_ID="<id страницы>"  # страница lab7-gantsevich-notion, к которой подключена интеграция
python3 build_workspace.py
```

Режим без сети (печать схемы и генерация CSV): `python3 build_workspace.py --dry-run`.
