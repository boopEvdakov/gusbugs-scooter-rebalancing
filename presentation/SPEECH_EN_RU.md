# Gusbugs — defense script / текст выступления (EN + RU)

10 minutes strict + 5 minutes Q&A. Planned: **9:30**.
10 минут строго + 5 минут вопросов. По плану: **9:30**.

| Speaker / Кто | Slides / Слайды | Time / Время |
|---|---|---|
| Bogdan / Богдан | 1–3, 13–14 | 2:25 |
| Rustam / Рустам | 4–5 | 1:20 |
| Sasha / Саша | 6–7 | 1:35 |
| Liliia / Лилия | 8–9 (live demo) | 2:00 |
| Stas / Стас | 10–12 | 2:10 |

**Before the talk / Перед выступлением:**
1. Run `start.bat` (or `docker compose up`).
2. Open http://127.0.0.1:8000/live.html?case=medium_daytime_s110 and press "🔴 Live: our agent".
3. When the vans start (about 14 s), press "Pause".
4. Keep slide 15 (backup) ready in case the demo fails.

Запустите `start.bat` или `docker compose up` и откройте эту ссылку. Нажмите «🔴 Live: our agent», а когда
фургоны тронутся (около 14 с), нажмите «Pause». Запасной слайд 15 держите под рукой.

All numbers below are checked against the results in the repository.
Все цифры ниже сверены с результатами в репозитории.

---

## Slide 1 · Title — Bogdan · 0:15

**EN.** Good afternoon. We are team Gusbugs. Imagine you open a scooter app before your commute. The city
is full of scooters, but none is within walking distance. Our project makes sure there is one.

**RU.** Добрый день, мы команда Gusbugs. Представьте: вы открываете приложение кикшеринга перед работой.
Самокатов в городе полно, но ни одного рядом. Наш проект делает так, чтобы рядом самокат был.

## Slide 2 · The problem — Bogdan · 0:40

**EN.** Every morning people ride from home to metro stations and offices. During the day they go to the
centre, malls and parks; in the evening they go home or to bars. So scooters pile up where nobody needs them
next. The operator moves them with two to five vans of ten scooters each, and the vans start empty. All of it
must happen before the next time slot. Our goal has three parts:
- resolve every imbalance with the least driving;
- report when the last van finishes;
- re-plan immediately when a road is blocked during the trip.

**RU.** Утром люди едут из дома к метро и офисам, днём — в центр, в торговые центры и парки, вечером — домой
или в бары. Поэтому самокаты скапливаются там, где они больше не нужны. Оператор возит их фургонами: от двух
до пяти фургонов по десять мест, на старте пустые. Всё это нужно успеть до следующего отрезка дня. Цель
из трёх частей:
- убрать весь перекос, проехав как можно меньше;
- сообщить, когда закончит последний фургон;
- сразу перестроить маршрут, если дорогу перекрыли во время рейса.

## Slide 3 · Our agent — Bogdan · 0:40

**EN.** Our agent works in five steps:
1. It observes rides, stock, complaints and road closures.
2. A neural network predicts how many rides each zone will have in each hour.
3. Pheromone trails of past rides and UCB exploration turn that into a target number of scooters per zone.
4. A star finds the road paths, and simulated annealing finds the order of stops. We compared five
   optimisers, and annealing served the most rides in the full simulation.
5. When a road closes, the agent re-plans the rest of each van's route.

Every night it learns from the day's rides.

**RU.** Агент работает в пять шагов:
1. Он видит поездки, остатки самокатов, жалобы и перекрытия.
2. Нейросеть предсказывает, сколько поездок будет в каждой зоне в каждый час.
3. Феромоны прошлых поездок и разведка UCB превращают прогноз в целевое число самокатов на зону.
4. A* находит путь по дорогам, а имитация отжига — порядок остановок. Мы сравнили пять оптимизаторов, и в
   полной симуляции больше всего поездок обслужил отжиг.
5. Если дорогу перекрыли, агент перестраивает остаток маршрута каждого фургона.

Каждую ночь агент учится на поездках прошедшего дня.

## Slide 4 · A living city — Rustam · 0:50

**EN.** Our simulator behaves like a real city:
- demand depends on the type of the block and the hour, plus local demand that is not visible on the map;
- rush hours make offices, metro blocks and bridges up to twice as slow;
- there are announced events, like a bridge repair, construction or a concert;
- there are accidents that the driver learns about only during the trip;
- schools and the hospital have parking limits;
- customers send complaints.

The agent never sees the hidden demand or future accidents. It learns from rides, as a real operator would.

**RU.** Наш симулятор ведёт себя как настоящий город:
- спрос зависит от типа квартала и часа, плюс есть местный спрос, которого не видно по карте;
- в час пик офисы, метро и мосты проезжаются до двух раз дольше;
- бывают объявленные события: ремонт моста, стройка, концерт;
- бывают ДТП, о которых водитель узнаёт только в пути;
- у школ и больницы есть лимит парковки;
- клиенты пишут жалобы.

Агент не видит скрытый спрос и будущие ДТП, он учится по поездкам, как настоящий оператор.

## Slide 5 · Honest limits — Rustam · 0:30

**EN.** The cities are synthetic. Weather and seasons are not modelled, as the brief allows. We see only rides
that happened, so a customer who found no scooter is invisible to us: demand is censored. Charging is
automatic, and the tariffs are illustrative.

**RU.** Города синтетические. Погоду и сезоны мы не моделируем, бриф это разрешает. Мы видим только
состоявшиеся поездки, поэтому клиент, не нашедший самокат, для нас невидим: спрос цензурирован. Зарядка
автоматическая, тарифы условные.

## Slide 6 · Neural network + exploration — Sasha · 0:50

**EN.** The network answers one question: how many rides should we expect in this zone at this hour? It uses
the zone's features, the time, the weekday and holidays. On unseen days its prediction correlates with real
demand at 0.80, against 0.62 for a single-layer perceptron. But a model needs evidence: if a street had no
scooters, zero rides there tell us nothing. So UCB1 sends a few scooters to zones we rarely observe, and
tomorrow's training data covers them too.

**RU.** Нейросеть отвечает на один вопрос: сколько поездок ждать в этой зоне в этот час? Она смотрит на
признаки зоны, время, день недели и праздники. На невиданных днях корреляция с настоящим спросом 0,80, у
однослойного перцептрона 0,62. Но модели нужны данные: если на улице не было самокатов, ноль поездок ничего
не говорит. Поэтому UCB1 отправляет часть самокатов в редко наблюдаемые зоны, и завтра в обучении будут и
они.

## Slide 7 · ACO pheromones + Shapley — Sasha · 0:45

**EN.** A ride tells us where scooters will go. Frequent trips strengthen a corridor, and every night the trail
evaporates, so old habits fade. We switched every feature on and off in all 128 combinations and measured each
one's fair share with Shapley values:
- exploration adds 6.4 percentage points of served rides;
- pheromones add 2.1;
- annealing routes add 1.7;
- the network adds 1.5.

All on, we serve 72.2 percent of requests; all off, 59.2.

**RU.** Поездка подсказывает, куда уедут самокаты. Частые поездки усиливают след на коридоре, а каждую ночь
след испаряется, и старые привычки забываются. Мы включали и выключали каждую фичу во всех 128 сочетаниях
и честно посчитали вклад каждой значениями Шепли:
- разведка даёт 6,4 процентного пункта обслуженных поездок;
- феромоны — 2,1;
- маршруты отжигом — 1,7;
- нейросеть — 1,5.

Всё включено — обслуживаем 72,2% запросов, всё выключено — 59,2%.

## Slide 8 · Van routing — Liliia · 0:50

**EN.** Routing has two parts.
1. A star finds the path between two stops on the road graph. The weight of a road is its travel time, which
   depends on the hour.
2. The order of stops and the number of scooters per stop must respect hard constraints: ten scooters per
   van, a two-hour shift and the quiet zones.

We compared five optimisers on the same tasks. Annealing, Tabu and GA were within a few percent, while greedy
and Ant System were clearly worse. So we chose by the full city: over all four weeks with annealing the agent
served 68.3 percent of rides, against 66.8 with Tabu and 66.6 with GA, with zero violations.

**RU.** Маршрут — это две задачи.
1. A* находит путь между двумя остановками по графу дорог. Вес дороги — время проезда, оно зависит от часа.
2. Порядок остановок и число самокатов на каждой должны соблюдать жёсткие ограничения: десять мест в
   фургоне, смена два часа, тихие зоны.

Мы сравнили пять оптимизаторов на одних и тех же задачах. Отжиг, табу и GA шли в пределах нескольких
процентов, жадный и муравьиный — заметно хуже. Поэтому выбирали по целому городу: за все четыре недели с
отжигом агент обслужил 68,3% поездок, с табу 66,8%, с GA 66,6%, нарушений ноль.

## Slide 9 · Road closed — live demo — Liliia · 1:10

**EN (first part, ~20 s).** On the shared benchmark the closures were not told to our solver in advance.
- Without any reaction, 248 of 330 hard plans were rejected: a van drove into a closed road.
- A detour alone completed every plan, at 72.6 kilometres on average.
- Re-planning the remaining stops completed every plan too, and cut that to 67.7.

*Switch to the browser: speed 40x, press "Start". Click a road in front of a van. Point at the planner badge
and the ⟳ marker. About 25 seconds.*

**EN (during the demo).** This is the visualizer all teams share, with our agent plugged in, and time runs like
a real clock. I block a road now. The vans already driving report where they are, and annealing re-plans the
rest in one and a half seconds; at night it gets three times longer. At the end the official evaluator checks
the whole trip.

**RU (первая часть, ~20 с).** В общем бенчмарке решатель заранее не знал о перекрытиях.
- Без реакции 248 из 330 планов hard были отклонены: фургон въезжал на закрытую дорогу.
- Простой объезд сделал все планы полными, в среднем 72,6 км.
- Перепланирование оставшихся остановок тоже сделало все планы полными и сократило пробег до 67,7 км.

*Переключаемся в браузер: скорость 40x, «Start», клик по дороге перед фургоном. Показываем значок
планировщика и маркер ⟳. Около 25 секунд.*

**RU (во время демо).** Это общий визуализатор всех команд с подключённым нашим агентом, время идёт как
настоящее. Сейчас я перекрываю дорогу. Фургоны в пути сообщают, где они, и отжиг перестраивает остаток за
полторы секунды, ночью у него в три раза больше времени. В конце официальный оценщик проверяет всю поездку.

## Slide 10 · Shared benchmark results — Stas · 1:00

**EN.** Every leg of our solutions has an explicit road path, and the official evaluator checks it. All 1000
of our solutions are complete. Compared with the greedy baseline, the average distance falls:
- on easy, from 18.4 to 8.1 kilometres;
- on medium, from 71.8 to 26.0;
- on hard, from 216.5 to 71.9.

On hard the last van finishes at 52 minutes instead of 112. We are better on both metrics in 985 of 991
cases. And how far are we from perfect? On small cases an exact A star search proves the optimum, and our
solver is on average 2.1 percent above it.

**RU.** У каждого участка наших решений явный путь по дорогам, и официальный оценщик его проверяет. Все 1000
решений полные. Средний пробег по сравнению с базовым жадным методом:
- на easy — с 18,4 до 8,1 км;
- на medium — с 71,8 до 26,0;
- на hard — с 216,5 до 71,9.

На hard последний фургон заканчивает на 52-й минуте вместо 112-й. По обеим метрикам мы лучше в 985 из 991
сценария. А насколько мы далеки от идеала? На маленьких сценариях точный поиск A* доказывает оптимум, и наш
решатель в среднем всего на 2,1% длиннее.

## Slide 11 · Product value — Stas · 0:40

**EN.** Back to the full-day city, hard scenario, three demand seeds. The share of rides served grows from 55.9
to 66.9 percent. That is plus 11 percentage points, with zero constraint violations, and plus 3.2 thousand
roubles of profit per day, or 15 percent, at illustrative tariffs. A separate experiment places the van depots:
three well-placed depots cut van kilometres by 40 percent and add 1.6 thousand roubles a day.

**RU.** Возвращаемся к городу целого дня: сценарий hard, три сида спроса. Доля обслуженных поездок растёт с
55,9 до 66,9%. Это плюс 11 процентных пунктов при нуле нарушений и плюс 3,2 тысячи рублей прибыли в день,
или 15%, при условных тарифах. Отдельный эксперимент подбирает места баз: три правильно расположенные базы
сокращают пробег фургонов на 40% и дают ещё 1,6 тысячи рублей в день.

## Slide 12 · Pros & Cons — Stas · 0:30

**EN.**
- **Pros:** complete solutions in all 1000 cases, real-time re-planning, 2.1 percent from the optimum on small
  cases, and one method in both simulations: A star plus annealing.
- **Cons:** on hard cases annealing runs can differ by about ten kilometres; we know the optimum only for small
  cases; on the easiest city a static layout is slightly better, 81.5 against 81.2 percent; and after a city
  event ends, the agent on medium recovers more slowly.

**RU.**
- **Плюсы:** полные решения во всех 1000 сценариях, перепланирование в реальном времени, 2,1% до оптимума
  на маленьких сценариях и один метод в обеих симуляциях — A* плюс отжиг.
- **Минусы:** на hard запуски отжига отличаются примерно на 10 км; оптимум мы знаем только для маленьких
  сценариев; в самом простом городе статичная расстановка чуть лучше, 81,5 против 81,2%; а после окончания
  события в городе агент на medium восстанавливается медленнее.

## Slide 13 · Future work — Bogdan · 0:30

**EN.** Next steps:
- exact optima and lower bounds for the larger cities;
- estimating the demand we never see, when a station runs empty in the middle of an hour.

We also plan to grow our API for integrations. Today it already accepts maps, user complaints and scooter
telemetry, returns van plans and re-plans live. Next come:
- authentication and webhooks;
- importing the standard GBFS feed of scooter positions;
- sending tasks straight to drivers' apps and bonus offers to the rider app.

**RU.** Дальше:
- точные оптимумы и нижние оценки для больших городов;
- оценка спроса, которого мы не видим, когда самокаты в зоне кончаются в середине часа.

Ещё мы планируем расширить API для интеграции с приложениями и сервисами. Уже сейчас оно принимает
карты, жалобы пользователей и телеметрию самокатов, выдаёт планы фургонов и перепланирует вживую. Следующие
шаги:
- авторизация и вебхуки;
- импорт стандартного фида GBFS с положением самокатов;
- отправка заданий прямо в приложение водителя и бонусов в приложение клиента.

## Slide 14 · Team and code — Bogdan · 0:20

*While showing the repository / показывая репозиторий:*

**EN.** This slide shows who did what. The code is on GitHub, with instructions in English and in Russian,
so that Russian operators can adopt it more easily, and it starts with one command in Docker. We used the
shared benchmark and visualizer of another team, and LLM coding assistants as the rules allow. Thank you —
we are happy to take your questions.

**RU.** На этом слайде — кто что сделал. Код лежит на GitHub, инструкции на английском и на русском, чтобы
российским компаниям было проще его внедрить, и запускается одной командой в Docker. Мы использовали
общий бенчмарк и визуализатор другой команды и, как разрешают правила, ИИ-ассистенты для кода. Спасибо,
ждём ваших вопросов.

## Slide 15 · Backup (outside the 10 minutes) — Liliia

**EN.** If the live demo fails: this is a recording of the same case. Without any reaction the plan is rejected;
with re-planning the trip is complete at 23.2 kilometres, against 61.2 for greedy.

**RU.** Если живое демо не запустилось: это запись того же сценария. Без реакции план отклонён; с
перепланированием поездка полная, 23,2 км, у жадного 61,2 км.

---

## Q&A cheat sheet / Шпаргалка для вопросов

| Question / Вопрос | Short answer (EN) | Короткий ответ (RU) |
|---|---|---|
| Why A* and also UCS? / Почему A* и ещё UCS? | The city planner needs distances between all pairs of 132 blocks, and one UCS pass gives a block's distances to all others. A* answers one pair; we use it for the drawn paths and in the shared benchmark. Same optimal paths. | Городу нужны расстояния между всеми парами из 132 кварталов: один проход UCS даёт их сразу. A* отвечает на одну пару — им строим путь на карте и в бенчмарке. Пути одинаковые. |
| Why annealing, not GA? / Почему отжиг, а не GA? | We tested both in the full simulation: annealing +1.7 p.p. rides over GA (hard, 3 seeds); in the shared benchmark 9–14% fewer km on hard at equal compute time. | Проверили в полной симуляции: отжиг +1,7 п.п. к GA (hard, 3 сида); в бенчмарке на hard на 9–14% меньше км при равном времени. |
| Does the agent cheat? / Агент подглядывает? | No. The evaluator hides the true demand, future accidents and future complaints. | Нет. Оценщик скрывает истинный спрос, будущие ДТП и будущие жалобы. |
| How do you know it is good? / Откуда известно, что хорошо? | The official evaluator accepted all 1000 solutions; on small cases we are 2.1% from the proven optimum. | Официальный оценщик принял все 1000 решений; на маленьких сценариях до доказанного оптимума 2,1%. |
| Accident right in front of a van? / ДТП прямо перед фургоном? | The van stops at the last open block before it, and the rest is re-planned in a fraction of a second around the block. | Фургон встаёт в последнем открытом квартале перед аварией, остаток перестраивается в обход за доли секунды. |
| What is not modelled? / Что не моделируете? | Weather, seasons, real tariffs; the cities are synthetic. | Погоду, сезоны, реальные тарифы; города синтетические. |
| Why 66.9% on slide 11 but 68.3% on slide 8? / Почему 66,9% и 68,3%? | Slide 11 counts days 8–28 (after the first learning week), slide 8 counts all four weeks. Same agent. | На слайде 11 — дни 8–28, после первой недели обучения; на слайде 8 — все 4 недели. Агент тот же. |
| PSO? | A side experiment: it tuned four numbers of the agent; on test seeds +1 p.p. rides but no more profit and +5 km, so we kept the defaults. | Дополнительный эксперимент: подбирал 4 числа агента; на тестовых сидах +1 п.п., но прибыль та же и +5 км, поэтому оставили значения по умолчанию. |
