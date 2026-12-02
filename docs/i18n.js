// RU / EN switch for app.html (the city map). The page is written in Russian; in English mode every Russian
// phrase on the page (static text, text drawn later by scripts, tooltips, placeholders, dialogs) is replaced from
// the dictionary below. Switching back restores the original text. The choice is kept in localStorage.
(function () {
  "use strict";
  const KEY = "scooter_ops_lang";
  // Russian -> English. Longer phrases win over shorter ones, so fragments of template strings can be listed too.
  const D = {
    // top bar, titles
    "Scooter Ops — карта, симуляция, API": "Scooter Ops — map, simulation, API",
    "Меню": "Menu", "карта не выбрана": "no map selected", "API: проверяю…": "API: checking…",
    "API: подключено ✓": "API: connected ✓", "API: нет связи — запустите start.bat": "API: no connection — run start.bat",
    "← демо-страница": "← demo page", "общий бенчмарк v2 →": "shared benchmark v2 →", "▶ Симулировать": "▶ Simulate",
    "офлайн: редактор без API": "offline: editor without API", "(не сохранена)": "(not saved)", "(импорт)": "(imported)",
    "(шаблон бенчмарка)": "(benchmark template)",
    // map section
    "🗺 Карта": "🗺 Map", "Открыть": "Open", "Новая карта": "New map", "с рекой": "with a river", "пустая": "empty",
    "Создать": "Create", "название": "name", "Сохранить в API": "Save to API", "Удалить": "Delete",
    "кварталов по 500 м": "blocks of 500 m", "зон": "zones", "баз": "depots",
    // editor
    "✏️ Редактор карты": "✏️ Map editor", "Режим": "Mode", "Смотреть": "View", "Рисовать": "Paint", "Жалоба": "Complaint",
    "Дни события": "Event days", "ДТП: в рейс": "Accident: trip at", "через": "after", "мин": "min",
    "ДТП заранее неизвестно: фургоны узнают о нём в пути (день — из поля «с»), агент перепланирует остаток маршрута.":
      "An accident is not known in advance: vans learn about it on the road (the day comes from the “from” field), and the agent re-plans the rest of the route.",
    "Зажмите и ведите мышью, чтобы рисовать. Колесо — масштаб, перетаскивание (в режиме «Смотреть» или правой кнопкой) — сдвиг.":
      "Hold and drag the mouse to paint. Wheel — zoom, drag (in “View” mode or with the right button) — pan.",
    "Тихие зоны и события": "Quiet zones and events",
    "пока нет — используйте кисти": "none yet — use the brushes",
    // block types and brushes
    "Метро / транспорт": "Metro / transit", "Жильё": "Homes", "Метро": "Metro", "Офисы": "Offices", "ТЦ": "Mall",
    "Парк": "Park", "Бары": "Bars", "Вода": "Water", "Мост": "Bridge", "База": "Depot", "база": "depot", "базы": "depots",
    "Школа": "School", "Больница": "Hospital", "Площадь": "Square", "Театр": "Theatre", "Стройка": "Construction",
    "Ремонт моста": "Bridge repair", "Концерт": "Concert", "ДТП в рейсе": "Accident during a trip",
    "Убрать объект": "Remove object", "ДТП карты": "Map accident", "ДТП": "Accident", "Авария в квартале": "Crash in block",
    "ДТП в квартале": "Accident in block",
    "дни": "days", "день": "day", "День": "Day", "ч, ≤": "h, ≤", "ч, не больше": "h, at most", "кв.": "blocks",
    // features
    "🤖 Фичи агента": "🤖 Agent features",
    "🧠 Нейросеть спроса": "🧠 Demand neural network", "прогноз поездок по зоне и часу (Week 13)": "rides forecast per zone and hour (Week 13)",
    "🐜 Феромоны ACO": "🐜 ACO pheromones", "куда уезжают, где кучнее (Week 11)": "where rides go, where they cluster (Week 11)",
    "🔭 Разведка UCB": "🔭 UCB exploration", "часть парка исследует (Week 7)": "part of the fleet explores (Week 7)",
    "🔥 Маршруты: отжиг": "🔥 Routes: annealing", "имитация отжига (Week 6); выкл — жадный": "simulated annealing (Week 6); off — greedy",
    "🚧 События города": "🚧 City events", "объезды, запрет парковки у строек": "detours, no parking at construction sites",
    "🏫 Тихие зоны": "🏫 Quiet zones", "лимиты у школ, больниц, площадей": "limits at schools, hospitals, squares",
    "💰 Бонусы клиентам": "💰 Rider bonuses", "скидка за парковку в нужной зоне": "discount for parking in the right zone",
    "🎄 Праздничные правила": "🎄 Holiday rules", "экспертная система (Week 4)": "expert system (Week 4)",
    "💬 Учёт жалоб": "💬 Use complaints", "«нет самоката» = скрытый спрос": "“no scooter” = hidden demand",
    "Скидка-бонус": "Bonus discount",
    // vans
    "🚐 Парк фургонов": "🚐 Van fleet", "Вместимость фургона": "Van capacity", "Людей в фургоне": "Crew per van",
    "2 (грузят на 40% быстрее, +1000 ₽ за смену)": "2 (load 40% faster, +1000 ₽ per shift)",
    "Базы ставятся кистью 🏭 в редакторе. Ниже — число фургонов и длина смены в каждом окне.":
      "Depots are placed with the 🏭 brush in the editor. Below — the number of vans and the shift length in each window.",
    "05:00 развозка заряженных → утро": "05:00 deliver charged scooters → morning", "05:00 развозка": "05:00 delivery",
    "08:00 перед дневным слотом": "08:00 before the daytime slot", "15:00 перед вечерним слотом": "15:00 before the evening slot",
    "20:00 ночь пт/сб": "20:00 Fri/Sat night", "фургонов": "vans", "смена": "shift",
    "Где ставить базы? (p-медиана, отжиг)": "Where to put depots? (p-median, annealing)", "Баз до": "Up to",
    "Подобрать базы": "Find depots",
    "Агент прогоняется с текущими базами, по его остановкам считаются веса зон. Затем отжиг ищет p баз с минимальным взвешенным пробегом, и каждый вариант заново симулируется.":
      "The agent runs with the current depots, and its stops give the zone weights. Then annealing looks for p depots with the smallest weighted distance, and each option is simulated again.",
    "Вариант": "Option", "Обсл.": "Served", "км/д": "km/day", "Прибыль/д": "Profit/day", "сейчас:": "now:",
    "₽ в день": "₽ a day", "взять": "use", "Расчёт": "Computed in",
    "Оранжевые пунктирные квадраты на карте — лучший по прибыли вариант. «взять» ставит эти базы на карту.":
      "Orange dashed squares on the map are the most profitable option. “use” puts these depots on the map.",
    "Лучший вариант:": "Best option:", "баз(ы)": "depot(s)", "₽/день": "₽/day",
    "Базы заменены — сохраните карту и пересчитайте симуляцию": "Depots replaced — save the map and run the simulation again",
    // city and demand
    "🏙 Город и спрос": "🏙 City and demand", "Самокатов": "Scooters", "Уровень спроса": "Demand level",
    "Дней симуляции": "Simulated days", "Жалуются из потерянных": "Lost riders who complain", "Сид спроса": "Demand seed",
    "Скрытые особенности зон": "Hidden zone features", "спрос, которого нет на карте (общежитие, кафе…)": "demand that is not on the map (dorm, café…)",
    "Пробки": "Traffic",
    "время в пути зависит от часа: пики 07–10 и 17–20, офисы, метро и мосты стоят дольше":
      "travel time depends on the hour: peaks 07–10 and 17–20, offices, metro and bridges are slower",
    "Сравнить с": "Compare with", "без перебалансировки": "no rebalancing", "агентом со всеми фичами": "agent with all features",
    "не сравнивать": "no comparison",
    "«Со всеми фичами» показывает, сколько стоят выключенные фичи на этой карте.":
      "“With all features” shows what the switched-off features are worth on this map.",
    // complaints, telemetry, API
    "💬 Жалобы, телеметрия, API": "💬 Complaints, telemetry, API", "Тип жалобы": "Complaint type",
    "нет самоката рядом": "no scooter nearby", "заставлен тротуар": "pavement blocked", "сломанный самокат": "broken scooter",
    "другое": "other",
    "Режим «Жалоба» в редакторе: клик по кварталу отправляет жалобу в API. «Нет самоката» агент использует как подсказку о скрытом спросе, «заставлен тротуар» — как мягкий лимит парковки.":
      "“Complaint” mode in the editor: a click on a block sends a complaint to the API. The agent uses “no scooter” as a hint of hidden demand and “pavement blocked” as a soft parking limit.",
    "Отправить тестовую телеметрию": "Send test telemetry", "План фургонов «сейчас»": "Van plan “now”",
    "— список эндпоинтов. Проверка:": "— list of endpoints. Check:",
    "жалоб нет": "no complaints", "(шаблон — сохраните карту, чтобы принимать жалобы)": "(template — save the map to accept complaints)",
    "💬 нет самоката": "💬 no scooter", "🧱 тротуар": "🧱 pavement", "🔧 сломан": "🔧 broken",
    "Текст жалобы (необязательно):": "Complaint text (optional):", "Жалоба отправлена в API": "Complaint sent to the API",
    "Сначала сохраните карту в API — жалобы привязываются к ней": "Save the map to the API first — complaints are tied to it",
    "Сохраните карту в API и отправьте телеметрию": "Save the map to the API and send telemetry",
    "Сохраните карту в API": "Save the map to the API",
    "Телеметрия отправлена — синие круги на карте": "Telemetry sent — blue circles on the map",
    "Статистика (GET /api/stats)": "Statistics (GET /api/stats)", "(синие круги на карте), средний заряд": "(blue circles on the map), average charge",
    "разряжено": "low battery", "Поездок": "Rides", "средняя": "average", "Жалоб": "Complaints", "жалоб": "complaints",
    "поездки по часам 0–23": "rides by hour 0–23", "парка скучены в": "of the fleet piled up in",
    "нажмите «План фургонов „сейчас“»": "press “Van plan now”",
    "План 08:00–10:00:": "Plan 08:00–10:00:", "фургон(а)": "van(s)", "перевезти": "move", "самокатов": "scooters",
    "нарушений": "violations", "План:": "Plan:",
    // live trip
    "🔴 Живой рейс (реальное время)": "🔴 Live trip (real time)",
    "Полная симуляция города со всеми фичами идёт до выбранной операции и замирает: фургоны выезжают,":
      "The full city simulation with all features runs up to the chosen operation and freezes: the vans leave,",
    "часы идут как настоящие (×1). Клик по кварталу на карте = ДТП прямо сейчас: фургоны в пути останавливаются в своём":
      "the clock runs in real time (×1). A click on a block = an accident right now: vans on the road stop in their",
    "квартале, агент перестраивает остаток маршрута (пути A*/UCS по новому графу, порядок — точный перебор или отжиг; ночью":
      "block, and the agent rebuilds the rest of the route (paths by A*/UCS on the new graph, stop order by exact search or annealing; at night",
    "у отжига в 3 раза больше итераций). ДТП, нарисованные кистью 💥 на этот день и час, объявляются в свою минуту: до этого агент о них не знает и едет":
      "annealing gets 3× more iterations). Accidents painted with the 💥 brush for this day and hour are announced at their minute: until then the agent does not know about them and drives",
    "по старому плану (на карте ⏳ и время), в эту минуту маршруты перестраиваются (на карте красный 💥).":
      "the old plan (⏳ and the time on the map); at that minute the routes are rebuilt (red 💥 on the map).",
    "Скорость": "Speed", "×1 (реальное время)": "×1 (real time)", "▶ Начать живой рейс": "▶ Start live trip",
    "💥 Случайное ДТП": "💥 Random accident", "Симулирую город до дня": "Simulating the city up to day",
    "Фургоны выехали в": "Vans left at", "фург.": "vans", "клик по кварталу = ДТП сейчас": "click a block = accident now",
    "Город просчитан до этой операции за": "City simulated up to this operation in", "в пути": "in transit:",
    "маршруты перестроены за": "routes rebuilt in", "всё за": "all done in", "перепланировано": "re-planned",
    "впереди событие карты:": "map event ahead:", "⟳ перепланирование…": "⟳ re-planning…", "едут": "driving",
    "пауза": "paused", "Все фургоны вернулись:": "All vans are back:", "Сначала запустите живой рейс": "Start a live trip first",
    "Идёт перепланирование — секунду": "Re-planning — one second", "Базу перекрыть нельзя": "A depot cannot be closed",
    "Впереди фургонов нет подходящего квартала": "No suitable block ahead of the vans",
    ": агент о нём пока не знает": ": the agent does not know about it yet", "ДТП произойдёт в": "Accident will happen at",
    "в квартале": "in block", "на центральном мосту": "on the central bridge", "на южном мосту": "on the south bridge",
    "на северном мосту": "on the north bridge", "в деловом центре: квартал перекрыт": "in the business centre: block closed", "сейчас фургон — выберите другой": "a van is there now — choose another one",
    "точный перебор": "exact search", "отжиг": "annealing",
    // results
    "📊 Результат симуляции": "📊 Simulation result", "Нажмите «▶ Симулировать».": "Press “▶ Simulate”.",
    "Итог симуляции": "Simulation summary", "Агент": "Agent", "Без перебалансировки": "No rebalancing",
    "Без перебал.": "No rebal.", "Все фичи": "All features", "Обслужено": "Served", "Прибыль/день, ₽": "Profit/day, ₽",
    "Фургоны, км/день": "Vans, km/day", "Тихие зоны (превыш.)": "Quiet zones (excess)", "Бонусы, ₽/день": "Bonuses, ₽/day",
    "Нарушения": "Violations", "Время выполнения, мин (среднее)": "Completion time, min (mean)",
    "ДТП / перепланировано": "Accidents / re-planned", "Score бенчмарка": "Benchmark score", "дн.": "days",
    "расчёт": "computed in", "соб.": "events",
    "обслужено по дням: синий — агент, оранж. — сравнение": "served per day: blue — agent, orange — comparison",
    "свободных самокатов:": "free scooters:", "потеряно клиентов за час:": "riders lost this hour:",
    "свободных": "free", "потеряно за час": "lost this hour", "маршруты перепланированы": "routes re-planned",
    "без перепланирования было бы": "without re-planning it would be", "без перепланирования": "without re-planning",
    "-й мин": " min", "на": "at", "⏳ считаю…": "⏳ computing…", "Ошибка симуляции:": "Simulation error:",
    "Ошибка:": "Error:", "Не удалось:": "Failed:", "Не JSON карты:": "Not a map JSON:",
    // legend, zoom, misc
    "свободные самокаты": "free scooters", "потерянные клиенты": "lost riders", "💰 бонус": "💰 bonus",
    "тихие зоны": "quiet zones", "события": "events", "жалоба": "complaint", "весь город": "whole city",
    "Карта сохранена в API:": "Map saved to the API:", "Сначала откройте карту": "Open a map first",
    "Удалить карту из API?": "Delete the map from the API?", "Шаблоны удалить нельзя": "Templates cannot be deleted",
    "База ставится на квартал, не на воду": "A depot goes on a block, not on water",
    "Ремонт ставится на мост": "A repair goes on a bridge", "Откройте": "Open",
    // offline box
    "Сервер не запущен — симуляция и сохранение карт недоступны": "The server is not running — simulation and saving maps are unavailable",
    "Эта страница работает только вместе с локальным сервером из репозитория. Редактор карты доступен и без него.":
      "This page works only together with the local server from the repository. The map editor works without it.",
    "Windows: двойной клик по": "Windows: double-click", "в корне репозитория. macOS / Linux:": "in the repository root. macOS / Linux:",
    "Или вручную:": "Or by hand:", ", затем": ", then", "на своём компьютере. Ссылка с 127.0.0.1 с чужого компьютера не откроется: это адрес «этот компьютер».":
      "on your own computer. A 127.0.0.1 link will not open on another computer: it means “this computer”.",
    "Если порт 8000 занят:": "If port 8000 is busy:", "(Windows) или": "(Windows) or", ", и откройте :8080.": ", and open :8080.",
    "Проверить снова": "Check again", "Работать без API": "Work without API",
    "Страница открыта как": "The page is opened as", "файл (file://)": "a file (file://)", "; запрос к": "; the request to",
    "/api/maps не прошёл:": "/api/maps failed:",
    "Нет связи с API: запустите python server/app.py и откройте http://127.0.0.1:8000/app.html":
      "No connection to the API: run python server/app.py and open http://127.0.0.1:8000/app.html",
    "Нет связи с API: запустите start.bat": "No connection to the API: run start.bat",
    "Нужен сервер: python server/app.py": "A server is needed: python server/app.py",
    "API не запущен: редактор работает, симуляция — после python server/app.py":
      "The API is not running: the editor works, the simulation needs python server/app.py",
    "км": "km", "с": "s", "по": "to", "мин)": "min)", "в": "at", "нет": "none",
  };
  // a fragment "с" / "по" / "на" must be a whole word; Cyrillic letters around a match block it
  const keys = Object.keys(D).sort((a, b) => b.length - a.length);
  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const RE = new RegExp("(?<![А-Яа-яЁё])(?:" + keys.map(esc).join("|") + ")(?![А-Яа-яЁё])", "g");
  const CYR = /[А-Яа-яЁё]/;
  // a text node that is only "с" / "по" is the "from … to" of the event days, not "seconds"
  const WHOLE = { "с": "from", "по": "to" };
  const tr = (s) => {
    if (!s || !CYR.test(s)) return s;
    const k = s.trim();
    if (WHOLE[k]) return s.replace(k, WHOLE[k]);
    return s.replace(RE, (m) => D[m] ?? m);
  };
  // simple plural fix for "2 depot" etc. after the replacement
  const fix = (s) => s.replace(/\b1 depots\b/g, "1 depot").replace(/\b1 vans\b/g, "1 van");

  let lang = localStorage.getItem(KEY) === "en" ? "en" : "ru";
  const origText = new WeakMap();           // text node -> original Russian text
  const origAttr = new WeakMap();           // element -> {attr: original}
  const ATTRS = ["title", "placeholder", "aria-label"];
  let busy = false;

  function doText(n) {
    const v = n.nodeValue;
    if (!CYR.test(v)) return;
    const t = fix(tr(v));
    if (t !== v) { origText.set(n, v); n.nodeValue = t; }
  }
  function doAttrs(e) {
    for (const a of ATTRS) {
      const v = e.getAttribute && e.getAttribute(a);
      if (v && CYR.test(v)) {
        const t = fix(tr(v));
        if (t === v) continue;              // nothing to translate: do not touch it, or the observer loops
        const o = origAttr.get(e) || {}; o[a] = v; origAttr.set(e, o);
        e.setAttribute(a, t);
      }
    }
  }
  function walk(root) {
    if (root.nodeType === 3) return doText(root);
    if (root.nodeType !== 1 || root.tagName === "SCRIPT" || root.tagName === "STYLE") return;
    doAttrs(root);
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {
      acceptNode: (n) => (n.nodeType === 1 && (n.tagName === "SCRIPT" || n.tagName === "STYLE") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT) });
    let n; while ((n = w.nextNode())) n.nodeType === 3 ? doText(n) : doAttrs(n);
  }
  function restore(root) {
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    let n = root;
    do {
      if (n.nodeType === 3) { const o = origText.get(n); if (o !== undefined) { n.nodeValue = o; origText.delete(n); } }
      else { const o = origAttr.get(n); if (o) { for (const a in o) n.setAttribute(a, o[a]); origAttr.delete(n); } }
    } while ((n = w.nextNode()));
  }
  const obs = new MutationObserver((list) => {
    if (lang !== "en" || busy) return;
    busy = true;
    for (const m of list) {
      if (m.type === "characterData") doText(m.target);
      else if (m.type === "attributes") doAttrs(m.target);
      else m.addedNodes.forEach(walk);
    }
    busy = false;
  });
  // dialogs
  const _prompt = window.prompt.bind(window), _confirm = window.confirm.bind(window), _alert = window.alert.bind(window);
  window.prompt = (m, d) => _prompt(lang === "en" ? tr(m) : m, d);
  window.confirm = (m) => _confirm(lang === "en" ? tr(m) : m);
  window.alert = (m) => _alert(lang === "en" ? tr(String(m)) : m);

  const style = document.createElement("style");
  style.textContent = 'html[lang="en"] #legend.min::before { content: "ⓘ Legend"; }';
  document.head.appendChild(style);
  const T0 = document.title;
  const btn = document.createElement("button");
  btn.className = "ghost"; btn.id = "langBtn";
  btn.style.cssText = "font-weight:700;min-width:44px";
  function apply() {
    document.documentElement.lang = lang;
    btn.textContent = lang === "en" ? "RU" : "EN";
    btn.title = "Русский / English";
    if (lang === "en") {
      document.title = tr(T0);
      busy = true; walk(document.body); busy = false;
      obs.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
    } else {
      obs.disconnect(); document.title = T0; restore(document.body);
    }
  }
  btn.onclick = () => { lang = lang === "en" ? "ru" : "en"; localStorage.setItem(KEY, lang); apply(); };
  const top = document.getElementById("top"), run = document.getElementById("runBtn");
  if (top) top.insertBefore(btn, run || null);
  window.I18N = { tr: (s) => (lang === "en" ? fix(tr(s)) : s), get lang() { return lang; } };
  apply();
})();
