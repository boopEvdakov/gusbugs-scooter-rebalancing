# Gusbugs — defense script / текст выступления (EN + RU)

10 minutes strict + 5 minutes Q&A. Planned: **9:20**. 10 минут строго + 5 минут вопросов. По плану: **9:20**.

| Speaker / Кто | Part / Часть | Slides | Time |
|---|---|---|---|
| Bogdan Poliakh / Богдан Полях | intro, problem / введение, задача | 1–2 | 0:50 |
| Liliia Shagidulinna / Лилия Шагидулинна | van routing, real time, broken roads, shared benchmark, **demo 1** / маршруты, реальное время, ДТП, общий бенчмарк, **демо 1** | 3–5 | 2:25 |
| Rustam Gaynutdinov / Рустам Гайнутдинов | "we did not stop there": our living city, planning in it, what is missing / «на этом мы не остановились»: живой город, планирование в нём, чего не хватает | 6–7 | 1:35 |
| Aleksandr Voronin / Александр Воронин | ACO, network, exploration, PSO, our benchmarks, **demo 2** / ACO, нейросеть, разведка, PSO, наши бенчмарки, **демо 2** | 8–10 | 2:05 |
| Stanislav Saraev / Станислав Сараев | operator tools, API, scaling, product value, pros & cons / инструменты оператора, API, масштабирование, польза, плюсы и минусы | 11–13 | 1:55 |
| Bogdan Poliakh / Богдан Полях | team, QR codes, bilingual repo / команда, QR-коды, репозиторий на 2 языках | 14 | 0:30 |

**Before the talk / Перед выступлением:**
- Make the GitHub repository **public** after 08:50 (the QR codes lead there). / После 08:50 сделать репозиторий
  **публичным**, иначе QR-коды ведут в никуда.
- Run `start.bat` (or `docker compose up`). / Запустить `start.bat` или `docker compose up`.
- **Demo 1 tab:** http://127.0.0.1:8000/live.html?case=medium_daytime_s110 → "🔴 Live: our agent" → when the
  vans start (~14 s) press "Pause". / **Вкладка демо 1:** открыть ссылку, нажать «🔴 Live: our agent», когда фургоны
  тронутся (около 14 с) — «Pause».
- **Demo 2 tab:** http://127.0.0.1:8000/app.html?map=easy → panel "🔴 Живой рейс" → day 2, 08:00 → "▶ Начать
  живой рейс" → press ⏯ to pause. / **Вкладка демо 2:** открыть карту easy, панель «🔴 Живой рейс», день 2, 08:00,
  «▶ Начать живой рейс», затем ⏯ на паузу.
- Slide 15 (screenshots) is the backup if a demo fails. / Слайд 15 со скриншотами — запасной.

All numbers are checked against the results in the repository. / Все цифры сверены с результатами в репозитории.

---

## 1 · Title — Bogdan Poliakh · 0:15

**EN.** Good afternoon, we are team Gusbugs. Imagine you open a scooter app before your commute. The city is
full of scooters, but none is within walking distance. Our project makes sure there is one.

**RU.** Добрый день, мы команда Gusbugs. Представьте: вы открываете приложение кикшеринга перед работой.
Самокатов в городе полно, но ни одного рядом. Наш проект делает так, чтобы рядом самокат был.

## 2 · The problem — Bogdan Poliakh · 0:35

**EN.** In the morning people ride from home to the metro and offices; during the day to the centre, malls and
parks; in the evening home or to bars. So scooters pile up where nobody needs them next. The operator moves
them with two to five vans of ten scooters each, which start empty, and must finish before the next time slot.
Our goal has three parts:
- resolve every imbalance with the least driving;
- report when the last van finishes;
- re-plan at once when a road is blocked during the trip.

**RU.** Утром люди едут из дома к метро и офисам, днём — в центр, ТЦ и парки, вечером — домой или в бары.
Поэтому самокаты скапливаются там, где они дальше не нужны. Оператор возит их фургонами: от двух до пяти
фургонов по десять мест, на старте пустые, и успеть нужно до следующего отрезка дня. Цель из трёх частей:
- убрать весь перекос, проехав как можно меньше;
- сообщить, когда закончит последний фургон;
- сразу перестроить маршрут, если дорогу перекрыли во время рейса.

## 3 · Van routing on a road graph — Liliia Shagidulinna · 0:40

**EN.** We start with the shared benchmark that all teams use: 1000 cities as road graphs, stations with too
many or too few scooters, and vans of ten. Routing has two parts.
1. **The path between two stations:** A star, with the straight line as its heuristic. No road is shorter than
   a straight line, so A star always finds the shortest path.
2. **The order of stops:** a nearest-neighbour start, then simulated annealing, which improves the plan by
   small moves and sometimes accepts a worse one so it does not get stuck.

We also tried a genetic algorithm. With the same computing time, annealing drove 9 to 14 percent less on
hard cities, so annealing is our choice.

**RU.** Начинаем с общего бенчмарка, по которому проверяются все команды: 1000 городов в виде графа дорог,
парковки с излишком или недостачей и фургоны по десять мест. Маршрут — это две задачи.
1. **Путь между парковками:** A* с эвристикой «по прямой». Ни одна дорога не короче прямой, поэтому A* всегда
   находит кратчайший путь.
2. **Порядок остановок:** начинаем с ближайшего соседа, потом улучшаем имитацией отжига. Отжиг меняет план
   маленькими шагами и иногда принимает шаг похуже, чтобы не застрять.

Мы пробовали и генетический алгоритм, но при том же времени расчёта отжиг на сложных городах проезжал
на 9–14% меньше. Поэтому выбрали отжиг.

## 4 · A road closes during the trip — live demo 1 — Liliia Shagidulinna · 1:10

**EN (~20 s).** The hardest part of the brief: a road closes while the vans are already driving, and the solver
was not told in advance.
- Without any reaction, 248 of 330 hard plans were rejected, because a van drove into a closed road.
- A detour alone completed every plan, at 72.6 kilometres on average.
- Re-planning the remaining stops completed every plan too, and cut that to 67.7.

*Switch to demo tab 1: speed 40x, press "Start", click a road in front of a van; point at the planner badge and
the ⟳ marker (~25 s).*

**EN (during the demo).** This is the visualizer all teams share, with our agent plugged in, and time runs like a
real clock. I block this road now. The vans already driving report where they are, and we give annealing one and a
half seconds to re-plan the rest; at night it gets three times longer. At the end the official evaluator checks
the whole trip.

**RU (~20 с).** Самое сложное в брифе: дорогу перекрывают, когда фургоны уже едут, и решатель заранее об этом
не знает.
- Без реакции 248 из 330 планов hard отклонены: фургон въезжал на закрытую дорогу.
- Простой объезд делает все планы полными, в среднем 72,6 км.
- Перепланирование оставшихся остановок тоже делает все планы полными и сокращает пробег до 67,7 км.

*Переключаемся на вкладку демо 1: скорость 40x, «Start», клик по дороге перед фургоном, показываем значок
планировщика и маркер ⟳ (около 25 с).*

**RU (во время демо).** Это общий визуализатор всех команд с подключённым нашим агентом, время идёт как
настоящее. Сейчас я перекрываю эту дорогу. Фургоны в пути сообщают, где они, и мы даём отжигу полторы
секунды, чтобы перестроить остаток, ночью у него в три раза больше времени. В конце официальный оценщик проверяет всю
поездку.

## 5 · Shared benchmark results — Liliia Shagidulinna · 0:35

**EN.** All 1000 of our solutions are complete, with explicit road paths that the official evaluator checks.
Against the greedy baseline we drive 54 percent less on easy, 63 on medium and 66 on hard, and on hard the
last van finishes at 52 minutes instead of 112. How far from perfect are we? On small cases an exact A star
search proves the minimum among plans of our kind — vans pick up only where there is a surplus and drop only where
there is a deficit, without waiting — and we are on average only 2.1 percent above it.

**RU.** Все 1000 наших решений полные, у каждого явный путь по дорогам, который проверяет официальный
оценщик. По сравнению с жадным методом пробег меньше на 54% на easy, на 63% на medium и на 66% на hard, а на
hard последний фургон заканчивает на 52-й минуте вместо 112-й. Насколько мы далеки от идеала? На маленьких
сценариях точный поиск A* доказывает минимум среди планов нашего класса — фургон забирает только там, где
излишек, и отвозит только туда, где недостача, без ожидания, — и мы в среднем всего на 2,1% длиннее.

## 6 · "But we did not stop there": a living city — Rustam Gaynutdinov · 0:45

**EN.** But we decided not to stop there. A real operator does not get a list of surpluses: it has to guess
them. So we built our own city, a twelve-by-twelve grid with a river and three bridges:
- demand depends on the block type and the hour, plus local demand that the map does not show;
- rush hours make offices, the metro and bridges up to twice as slow;
- there are announced events, like a bridge repair, construction or a concert;
- accidents happen during the trip;
- customers send complaints.

The agent never sees the hidden demand or future accidents. It learns only from rides.

**RU.** Но на этом мы решили не останавливаться. Настоящему оператору никто не даёт список излишков, их нужно
угадать. Поэтому мы сделали свой город: сетка 12 на 12 кварталов с рекой и тремя мостами:
- спрос зависит от типа квартала и часа, плюс есть местный спрос, которого нет на карте;
- в час пик офисы, метро и мосты проезжаются до двух раз дольше;
- бывают объявленные события: ремонт моста, стройка, концерт;
- в рейсе случаются ДТП;
- клиенты пишут жалобы.

Скрытый спрос и будущие ДТП агент не видит, он учится только по поездкам.

## 7 · Planning in a living city — Rustam Gaynutdinov · 0:50

**EN.** In this city the planner has more rules to respect:
- **quiet zones:** no scooters at schools during lessons, at most two at the hospital;
- **construction:** no parking inside the fenced blocks;
- **announced closures:** a detour from the start;
- **an accident in the middle of a trip:** the van stops at the block where the news reaches it, and the rest
  is re-planned.

We compared five optimisers on the same routing tasks, then put the three best into the whole city. With
annealing the agent served the most rides: 68.3 percent, against 66.8 with Tabu and 66.6 with GA. What is still missing: weather and seasons; demand we never
see, when a customer finds no scooter; and real tariffs.

**RU.** В этом городе у планировщика больше правил:
- **тихие зоны:** у школ во время уроков ни одного самоката, у больницы не больше двух;
- **стройка:** в огороженных кварталах парковать нельзя;
- **объявленное перекрытие:** объезд с самого начала;
- **ДТП посреди рейса:** фургон останавливается в квартале, где его застала новость, и остаток
  перепланируется.

Мы сравнили пять оптимизаторов на одних и тех же задачах маршрутизации, а три лучших поставили в целый
город: с отжигом агент обслужил больше всего поездок — 68,3%, с табу 66,8%, с GA 66,6%. Чего ещё не хватает: погоды и сезонов, спроса, которого мы не видим, когда клиент
не нашёл самокат, и реальных тарифов.

## 8 · Where demand is: neural network + exploration — Aleksandr Voronin · 0:40

**EN.** First we predict demand. A small neural network takes the block, the hour, the weekday and holidays
and says how many rides to expect. On a held-out Monday, over all blocks and 24 hours, it correlates with true
demand at 0.80; a single-layer perceptron gets 0.62. But a street with no scooters shows zero rides even if people wanted them. So UCB1, the
exploration rule from Monte Carlo tree search, sends a few scooters to blocks we rarely observe, and the next
night the network learns from them too.

**RU.** Сначала прогнозируем спрос. Небольшая нейросеть берёт квартал, час, день недели и праздники и
говорит, сколько поездок ждать. На отложенном понедельнике, по всем кварталам и 24 часам, корреляция с
истинным спросом 0,80, у однослойного перцептрона 0,62. Но на улице без самокатов поездок ноль, даже если люди хотели ехать. Поэтому UCB1, правило
разведки из поиска по дереву Монте-Карло, отправляет часть самокатов в редко наблюдаемые кварталы, и
следующей ночью нейросеть учится и на них.

## 9 · ACO pheromones + what each feature is worth — Aleksandr Voronin · 0:35

**EN.** Rides also tell us where scooters will go: like ants, every ride leaves a pheromone trail on its
corridor, and every night it evaporates. We switched seven features on and off in all 128 combinations and
measured each one's fair share with Shapley values:
- exploration adds 6.4 points of served rides;
- pheromones add 2.1;
- annealing routes add 1.7;
- the network adds 1.5.

All on: 72 percent served; all off: 59.

**RU.** Поездки подсказывают и куда уедут самокаты: как у муравьёв, каждая поездка оставляет на коридоре
след-феромон, и каждую ночь он испаряется. Мы включали и выключали семь фич во всех 128 сочетаниях и
посчитали честный вклад каждой значениями Шепли:
- разведка даёт 6,4 пункта обслуженных поездок;
- феромоны — 2,1;
- маршруты отжигом — 1,7;
- нейросеть — 1,5.

Всё включено — обслуживаем 72%, всё выключено — 59%.

## 10 · Our benchmarks + live demo 2 — Aleksandr Voronin · 0:50

**EN (~25 s).** On our three city benchmarks the agent serves 71 percent of rides on medium and 68 on hard,
against 61 and 59 for a static layout, with zero violations by the evaluator's count. On the easy city, where the map explains
everything, a static layout is about as good. We also tuned the agent with particle swarm optimisation, PSO:
it found one more point of served rides but no more profit, so we kept our defaults.

*Switch to demo tab 2: press ⏯, click a block in front of a van (~25 s).*

**EN (during the demo).** Here is the same idea in our city: the whole simulation has run up to this morning
trip. I block this block now; the vans stop where they are, and the agent re-plans around it in a fraction of a
second.

**RU (~25 с).** На наших трёх бенчмарках города агент обслуживает 71% поездок на medium и 68% на hard,
против 61% и 59% у статичной расстановки, нарушений по счётчику оценщика ноль. На easy, где карта объясняет всё, статичная
расстановка почти так же хороша. Ещё мы подбирали настройки агента роем частиц, PSO: он нашёл ещё один
пункт обслуженных поездок, но не прибыль, поэтому оставили значения по умолчанию.

*Переключаемся на вкладку демо 2: ⏯, клик по кварталу перед фургоном (около 25 с).*

**RU (во время демо).** То же самое в нашем городе: полная симуляция дошла до этого утреннего рейса.
Перекрываю квартал. Фургоны встают там, где их застала новость, и агент за доли секунды перестраивает
маршрут в обход.

## 11 · Tools for the operator — Stanislav Saraev · 0:45

**EN.** Now, what the operator gets beyond routes.
- **Where to put depots:** a p-median problem, solved by annealing and checked by brute force. Three
  depots closer to the centre cut van kilometres by 40 percent and add 1.6 thousand roubles a day, on one demand seed.
- **Shortage alerts:** for example, "day 16, morning: district A3 ran out of scooters in 86 percent of the hours
  that started with stock; the agent estimates it was about 6 scooters short".
- **How many scooters to buy:** going from 150 to 225 scooters serves 9 more points of rides. But with one corner
  depot the vans eat the gain, and profit stays flat. With the three depots it works: plus 2.4 thousand roubles
  a day, about 32 roubles per added scooter per day. Divide the scooter's price by that, and you have the payback.

**RU.** Что получает оператор помимо маршрутов.
- **Где ставить базы:** задача p-медианы, решаем отжигом и проверяем полным перебором. Три базы ближе к
  центру сокращают пробег фургонов на 40% и дают +1,6 тыс. ₽ в день (на одном сиде спроса).
- **Оповещения о нехватке:** например, «день 16, утро: в районе A3 самокаты кончались в 86% часов, когда они там были;
  по оценке агента, не хватило примерно 6».
- **Сколько самокатов докупить:** со 150 до 225 самокатов обслуживаем на 9 пунктов больше поездок. Но с
  одной угловой базой выигрыш съедают фургоны, и прибыль не растёт. С тремя базами работает: +2,4 тыс. ₽ в день,
  около 32 ₽ в день на каждый добавленный самокат. Делим цену самоката на это число — получаем окупаемость.

## 12 · Scaling, API and future work — Stanislav Saraev · 0:40

**EN.** For the business: in the full-day city, hard scenario, the agent serves 66.9 percent of rides instead of
55.9, plus 11 points, and earns 3.2 thousand roubles more per day, plus 15 percent, at illustrative tariffs.
Our API already accepts maps, user complaints and scooter telemetry, returns van plans and re-plans live. Next we
plan to extend it for integrations with apps and services:
- authentication and webhooks;
- import of the standard GBFS feed;
- tasks straight to the drivers' app and bonus offers to the rider app.

Pilot plan: two weeks in shadow mode, then an A/B test on half of the districts, then full launch.

**RU.** Для бизнеса: в городе целого дня, сценарий hard, агент обслуживает 66,9% поездок вместо 55,9%, это
+11 пунктов, и зарабатывает на 3,2 тыс. ₽ в день больше, +15%, при условных тарифах. Наше API уже принимает
карты, жалобы пользователей и телеметрию самокатов, выдаёт планы фургонов и перепланирует вживую. Дальше
планируем расширить его для интеграций с приложениями и сервисами:
- авторизация и вебхуки;
- импорт стандартного фида GBFS;
- задания прямо в приложение водителя и бонусы в приложение клиента.

План пилота: две недели в теневом режиме, потом A/B-тест на половине районов, потом полный запуск.

## 13 · Pros & Cons — Stanislav Saraev · 0:30

**EN.**
- **Pros:** complete solutions in all 1000 shared cases, real-time re-planning, 2.1 percent from the optimum on
  small cases, and one method in both simulations: A star plus annealing.
- **Cons:** on hard cases annealing runs differ by about ten kilometres; we know the optimum only for small cases;
  on the easiest city a static layout is slightly better; and after a city event, the agent on medium recovers
  more slowly.

**RU.**
- **Плюсы:** полные решения во всех 1000 сценариях общего бенчмарка, перепланирование в реальном времени,
  2,1% до оптимума на маленьких сценариях и один метод в обеих симуляциях — A* плюс отжиг.
- **Минусы:** на hard запуски отжига отличаются примерно на 10 км; оптимум мы знаем только для маленьких
  сценариев; в самом простом городе статичная расстановка чуть лучше; после события в городе агент на
  medium восстанавливается медленнее.

## 14 · Team, code, QR codes — Bogdan Poliakh · 0:30

**EN.** This slide shows who did what. Scan the QR codes for our code on GitHub. The instructions are in English
and in Russian, so that Russian operators, our potential partners, can adopt it more easily, and it starts with
one command in Docker. We used the shared benchmark from Всеmogущие and the shared visualizer from team SOS, and LLM coding
assistants as the rules allow. Thank you — we are happy to take your questions.

**RU.** На этом слайде — кто что сделал. По QR-кодам — наш код на GitHub. Инструкции на английском и на
русском, чтобы российским компаниям, нашим потенциальным партнёрам, было проще его внедрить, а запускается
он одной командой в Docker. Мы использовали общий бенчмарк команды «Всеmogущие», общий визуализатор команды SOS и, как
разрешают правила, ИИ-ассистенты для кода. Спасибо, ждём ваших вопросов.

## 15 · Backup (outside the 10 minutes)

**EN.** If a live demo fails: these are screenshots of the same runs. In the shared benchmark, without any
reaction the plan is rejected; with re-planning it is complete at 23.2 kilometres, against 61.2 for greedy.

**RU.** Если живое демо не запустилось: это скриншоты тех же запусков. В общем бенчмарке без реакции план
отклонён; с перепланированием он полный, 23,2 км, у жадного 61,2 км.

## 16–17 · Demo videos (backup, outside the 10 minutes)

**EN.** If the laptop or the server fails, play the video instead of the live demo: slide 16 instead of demo 1
(slide 4), slide 17 instead of demo 2 (slide 10). Click the video to start it. The same files are in
`presentation/demo/`.

**RU.** Если ноутбук или сервер подвёл, вместо живого демо включаем видео: слайд 16 вместо демо 1 (слайд 4),
слайд 17 вместо демо 2 (слайд 10). Видео запускается кликом. Те же файлы лежат в `presentation/demo/`.

---

## Q&A cheat sheet / Шпаргалка для вопросов

| Question / Вопрос | Short answer (EN) | Короткий ответ (RU) |
|---|---|---|
| Why A* and also UCS? / Почему A* и ещё UCS? | The city planner needs distances between all pairs of 132 blocks; one UCS pass gives a block's distances to all others. A* answers one pair; we use it for the drawn paths and in the shared benchmark. Same optimal paths. | Городу нужны расстояния между всеми парами из 132 кварталов: один проход UCS даёт их сразу. A* отвечает на одну пару — им строим путь на карте и в бенчмарке. Пути одинаковые. |
| Why annealing, not GA? / Почему отжиг, а не GA? | City: +1.7 p.p. rides over GA (hard, 3 seeds). Shared benchmark: 9–14% fewer km on hard at equal compute time. | Город: +1,7 п.п. к GA (hard, 3 сида). Бенчмарк: на hard на 9–14% меньше км при равном времени расчёта. |
| Does the agent cheat? / Агент подглядывает? | No. The evaluator hides the true demand, future accidents and future complaints. | Нет. Оценщик скрывает истинный спрос, будущие ДТП и будущие жалобы. |
| How do you know it is good? / Откуда известно, что хорошо? | The official evaluator accepted all 1000 solutions; on small cases we are 2.1% from the proven optimum. | Официальный оценщик принял все 1000 решений; на маленьких сценариях до доказанного оптимума 2,1%. |
| Accident right in front of a van? / ДТП прямо перед фургоном? | The van stops at the last open block before it, and the rest is re-planned around it in a fraction of a second. | Фургон встаёт в последнем открытом квартале перед аварией, остаток перестраивается в обход за доли секунды. |
| Why 66.9% on slide 12 but 68.3% on slide 7? / Почему 66,9% и 68,3%? | Slide 12 counts days 8–28 (after the first learning week), slide 7 counts all four weeks. Same agent. | Слайд 12 — дни 8–28, после первой недели обучения; слайд 7 — все 4 недели. Агент тот же. |
| Why does buying scooters not pay with one depot? / Почему без баз докупка не окупается? | Three vans from one corner depot drive 70 → 117 km a day to keep 225 scooters in place; that costs as much as the extra rides earn. Depots near the centre keep it at 40 → 59 km. | Три фургона из одной угловой базы, чтобы обслуживать 225 самокатов, ездят 117 км в день вместо 70, и это стоит столько же, сколько приносят новые поездки. С базами у центра — 59 км вместо 40. |
| PSO? | A side experiment: it tuned four numbers of the agent; on test seeds +1 p.p. rides, the same profit and +5 km, so we kept the defaults. | Дополнительный эксперимент: подбирал 4 числа агента; на тестовых сидах +1 п.п., прибыль та же и +5 км, поэтому оставили значения по умолчанию. |
| Zero violations — and the quiet zones? / А тихие зоны? | "Zero" is the evaluator's violation counter: a van never dropped a scooter above a limit. Scooter-hours above the limits are counted separately (scooters already standing there when a limit starts, including ones the 05:00 delivery left before a school opens): 0 / 21.6 / 19.1 per day on easy / medium / hard. | «Ноль» — счётчик нарушений оценщика: фургон ни разу не поставил самокат сверх лимита. Самокато-часы сверх лимитов считаются отдельно (самокаты, которые уже стояли в зоне к началу запрета, в том числе оставленные развозкой в 05:00 до открытия школы): 0 / 21,6 / 19,1 в день на easy / medium / hard. |
| Is 2.1% from the true optimum? / 2,1% — от настоящего оптимума? | From the proven minimum among plans of our kind: pick up only at surpluses, drop only at deficits, no waiting, no relaying. | От доказанного минимума среди планов нашего класса: забор только из излишка, доставка только в недостачу, без ожидания и перевалки. |
| What is not modelled? / Что не моделируете? | Weather, seasons, real tariffs; the cities are synthetic. | Погоду, сезоны, реальные тарифы; города синтетические. |
