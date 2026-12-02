# Shared files from another team / Общие файлы другой команды

These files were made for all teams of the hackathon and are kept here **unchanged**: the shared visualizer by team
**SOS**, the uniform rules (and the benchmark in `../benchmarks_v2/`) by team **Всеmogущие**.
Эти файлы подготовлены для всех команд хакатона, здесь они лежат **без изменений**: общий визуализатор — команда
**SOS**, единые правила (и бенчмарк в `../benchmarks_v2/`) — команда **«Всеmogущие»**.

| File | What it is / Что это |
|---|---|
| `vizualizator.html` | (SOS) The shared visualizer: load a case, a solution and a reroute log / Общий визуализатор: сценарий, решение, журнал перепланирований |
| `VIZUALIZATOR_GUIDE.md` | (SOS) Solution format and how to load files / Формат решения и как загрузить файлы |
| `uniform_rules_for_everyone.txt` | (Всеmogущие) Uniform rules for comparing teams on benchmark v2 / Единые правила сравнения команд на бенчмарке v2 |

The benchmark itself is in [`../benchmarks_v2/`](../benchmarks_v2/).
Сам бенчмарк лежит в [`../benchmarks_v2/`](../benchmarks_v2/).

Our server serves a copy as `/vizualizator.html`. Our live page `/live.html` is built from it by
`shared_bench/make_live_page.py` and only adds the live mode.
Наш сервер отдаёт копию по адресу `/vizualizator.html`. Наша живая страница `/live.html` собирается из него
скриптом `shared_bench/make_live_page.py` и только добавляет живой режим.
