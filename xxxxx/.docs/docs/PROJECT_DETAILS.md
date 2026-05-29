# AI Plays Arkanoid — детальный обзор проекта

## 🎯 Что это?

Это **полноценная игра Arkanoid (Breakout)**, в которой **искусственный интеллект самостоятельно учится играть**. Без нейросетей. Без GPU. Без TensorFlow. Чистая математика, физическая симуляция, sklearn и хардкорная инженерия.

---

## 🧠 Система обучения (Reinforcement-inspired Learning)

### Как это работает (без нейросетей)

В основе лежит **не нейронная сеть**, а гибридный подход:

#### 1. Weight-based Strategy Selection
- 4 стратегии: **aggressive**, **conservative**, **precision**, **speed**
- Каждая имеет вес, который меняется от результатов:
  - Успех: `weight += 0.1 * confidence`
  - Потеря мяча: `weight -= 1.0` (жёсткий штраф)
  - Промах по кирпичу: `weight -= 0.05 * confidence`
- Веса нормализуются (сумма = 1.0)
- Стратегия выбирается случайно, но пропорционально весам

#### 2. RandomForestClassifier
- Обучается каждые 100 итераций на единственном признаке — скорости мяча
- Предсказывает вероятность успеха текущей стратегии
- Используется для динамической корректировки стратегии

#### 3. KMeans Clustering
- Кластеризует траектории мяча на 5 групп
- Анализирует разнообразие через нормализованную энтропию
- Помогает выявлять паттерны зацикливания

#### 4. Success Factors
- Отслеживает: скорость мяча, оставшиеся кирпичи, расстояние до мяча, уверенность предсказания
- Ведёт статистику успешности по каждому фактору

#### 5. Position Preferences
- Экран разделён на 10 сегментов по 80px
- Каждый сегмент отслеживает свою историю успехов/неудач

#### 6. Trajectory Pattern Analysis
- Паттерны траекторий индексируются по первым 3 точкам (квантованы до 20px)
- Отслеживается точность предсказания и成功率

### Lazy Loading
- Тяжёлый импорт sklearn происходит только при первом использовании
- Фоновый поток предзагружает модель во время старта игры (таймаут 3с)
- Обёртка `LazyLearningSystem` — ленивая инициализация с deferred import

### Персистентность
- Модель сохраняется в `ai/models/ai_model.json`
- Автосохранение каждые 3 секунды (throttled)
- Асинхронная загрузка при конструкторе

---

## 🏗️ Архитектура (20+ миксинов)

`AIPlayer` использует **множественное наследование**:

```
AIPlayer
├── InitMixin — валидация, env vars, настройка логирования
├── StateMixin — обновление состояния игры, кэширование, адаптивные вычисления
├── UtilsMixin — активация/деактивация, debug checks
├── CacheMixin — кэширование карты кирпичей
├── ResetMixin — сброс, save/load learning data
├── FallbackMixin — экстренные запасные движения
├── LearningMixin → LearningCore Part1 + Part2 — обучение
├── MetricsMixin — печать метрик, сохранение сессии
├── MovementMixin — адаптивная скорость, emergency mode
├── MovementHelpersMixin — move_paddle_towards
├── TargetCalculationMixin + TargetFallbackMixin — расчёт целей
├── LoopPreventionMixin — 11 детекторов зацикливания
├── TargetingMixin + TargetingCalculationMixin — система прицеливания
├── PositioningMainMixin + PositioningOptimizationMixin — оптимизация позиции
├── MovementCorePart1Mixin — ядро движения
├── DebugVisualizationMixin — визуализация AI на экране
└── AIPlayerTargetingMixin — интеграция targeting-системы
```

---

## 🎮 Модули и их взаимодействие

### game/ — Игровой движок (Pygame)

| Модуль | Назначение |
|--------|------------|
| `PyGameBall.py` | **Точка входа**: инициализация, главный цикл, мониторинг фризов |
| `game_config.py` | Константы: экран 800×600, 60 FPS, paddle 120×15, мяч 16×16 |
| `game_models.py` | Data-классы: Ball, Paddle, GameState |
| `game_state_container.py` | **Singleton** с 5 доменами (Physics, Game, AI, Cache, Logging), thread-safe |
| `level_generator.py` | 5 паттернов генерации уровней: grid, rows, columns, diagonal, scattered |
| `game_loop_physics.py` | **Фасад** физики → делегирует sub-модулям |
| `game_loop_physics_ball.py` | Движение мяча с **sub-stepping** (антитуннелинг на высокой скорости) |
| `game_loop_physics_paddle.py` | Коллизия paddle: top bounce (offset → angle) + side collision |
| `game_loop_physics_bricks.py` | Коллизия кирпичей с sub-stepping + сигнал обучения AI |
| `game_loop_physics_loss.py` | Диагностика потери мяча (20+ точек данных) + обучение |
| `game_loop_physics_restart.py` | Проверка победы, генерация нового уровня |
| `game_loop_ai.py` | Интеграция AI: update_game_state + move_paddle_towards |
| `game_loop_rendering.py` | Отрисовка кадра + HUD + AI debug визуализация |
| `game_loop_events.py` | Обработка клавиатуры (ESC, M) |
| `config/game_settings.py` | SettingsManager: валидация, миграция, env vars, atomic save |
| `config/level_settings.py` | LevelSettingsManager: сложность, seed, количество кирпичей |
| `physics/` | **Чистая физика**: ball, brick_collisions, game_state_loss, restart, training |

### ai/ — ИИ система (~70 файлов)

#### trajectory/ — Предсказание траектории
- `TrajectoryPredictor` — **симуляция реальной физики**: пошагово просчитывает отскоки мяча от стен, кирпичей и paddle
- 3 стратегии симуляции:
  - **Ultra-fast** (скорость ≥50, bricks ≥15): линейная проекция с отражениями
  - **Fast** (скорость ≥40, bricks ≥10): простой wall-bounce расчёт
  - **Full**: 500 шагов полной физической симуляции
- LRU-кэш на 200 записей с квантованием до 5px

#### strategy/ — Стратегия движения paddle
- `PaddleMovementStrategy` — оркестратор движения
- **Zone-based execution**: paddle двигается ТОЛЬКО когда мяч в separation zone И движется вниз
- `TargetTracker` — фиксация цели: paddle не меняет курс без доказательств
- `_handle_fixed_target` — сложная логика: wall bounce detection, brick bounce, target freeze, edge hit, hysteresis
- `_set_new_target` — anti-overshoot, target quantization (4px), stability threshold, protected source

#### targeting/ — Система прицеливания
- `TargetSelector` — выбор лучшего кирпича по углу, количеству, позиции
- `PositionCalculator` — расчёт оффсета paddle для попадания в цель
- `delta_y` correction: исправлена историческая ошибка (было `brick_y - paddle_y`, стало `paddle_y - brick_y`)
- `FewBricksCalculator` — для ≤10 кирпичей: brute-force тест углов
- `SafetyHelpers` — проверка границ безопасности

#### positioning/ — Оптимизация позиции
- `PositioningMain` — предсказание точки приземления
- `PositioningOptimization` — max-destruction: для ≤15 кирпичей тестирует 9 углов
- `FewBricksOptimizer` — оптимизация для малого числа кирпичей
- `CeilingBounceHandler` — обработка отскоков от потолка

#### learning/ — Машинное обучение
- `learning_core.py` (870 строк) — ядро: веса стратегий, success factors, trajectory patterns, KMeans, RandomForest
- `learning_analysis.py` — анализ, кластеризация, распознавание паттернов
- `learning_interface.py` — парсинг пользовательских подсказок на русском языке

#### loop_prevention — Антизацикливание (1,370 строк!)
**11 детекторов**:

| Детектор | Логика | Действие |
|----------|--------|----------|
| Big Swing | 2 самые частые позиции с альтернацией | Edge hit target |
| Movement Pattern | Счётчик смен направления | Edge hit target |
| Small Oscillations | Амплитуда 5-35px, 6 смен за 12 кадров | Edge hit target |
| Corner Oscillator | Амплитуда 2-9px, 4+ повтора за 6 кадров | Edge hit target |
| Paddle Oscillation | A↔B амплитуда >10px, 3+ цикла | Edge hit target |
| Position Alternation | Чередование пар позиций | Edge hit target |
| Cluster Oscillation | k-means кластеризация истории позиций | Edge hit target |
| Vertical Trajectories | \|vel_x\| < 8 длительное время | Edge hit target |
| Ceiling Bounces | 3+ отскока от потолка без удара по кирпичу | Edge hit target |
| Vertical Bounce Loop | variance Y < 100 за 8+ кадров | Edge hit target |
| No Brick Hit Timeout | Адаптивный таймаут (8-20с) от скорости + кирпичей | Edge hit target |

**Главное открытие — Edge Hit Target (Гипотеза #19)**:
Вместо того чтобы двигать paddle в центр предсказанной точки (что гарантирует потерю мяча при зацикливании), система вычисляет `landing_x ± paddle_half*0.88`. Мяч попадает на край paddle, получая **максимальную горизонтальную скорость**, и цикл разрывается.

---

## 🔥 Уникальные особенности

### 1. NO Neural Networks — принципиальный выбор
Вся система построена без нейросетей. Sklearn RandomForest + KMeans + reinforcement-style weight adjustment. Это сознательное архитектурное решение: проект доказывает, что сложное поведение можно получить без deep learning.

### 2. Physics-Faithful Simulation
Траектория предсказывается **полной пошаговой симуляцией физики**, а не аналитическими расчётами. Каждый отскок от стены, кирпича и paddle просчитывается так же, как в реальном игровом цикле. Это гарантирует, что предсказание совпадает с реальностью.

### 3. Separation Zone Principle
Paddle двигается **только** когда мяч находится в "зоне разделения" (между нижней границей кирпичей и верхней границей paddle) И движется вниз. В остальное время paddle стоит на месте. После установки цели paddle не меняет курс, пока траектория реально не изменится (`vel_x` change > 1.0).

### 4. Sub-Pixel Jitter Suppression
- Target quantization (4px grid)
- Stability threshold (5px)
- Hysteresis (2x tolerance после settling)
- Комбинация предотвращает дрожание paddle на ±1-3px из-за floating-point precision

### 5. Adaptive Calculation Skip
- >300px от paddle: пропуск расчётов каждый 3-й кадр
- Движение вверх: пропуск каждый 2-й кадр
- <100px: расчёт всегда

### 6. "Красная точка" — визуализация Landing Point
Историческая проблема: предсказанная точка приземления плавала по вертикали или появлялась на стенах. Исправлено: интерполяция между точками симуляции + clamp Y к `paddle_top - ball_radius`.

### 7. Target Freeze
За 5 кадров до удара мяча о paddle цель **замораживается**. Это предотвращает последние изменения, которые paddle физически не успеет отработать.

### 8. Anti-Overshoot
При смене знака направления (paddle был слева, теперь нужен справа) — **промежуточная цель** в 50px от текущей позиции, чтобы paddle не проскакивал мимо.

### 9. 8-секундный No-Brick-Hit Timeout
Адаптивная формула: `(60/ball_vel_y) * brick_factor`, где `brick_factor` = 0.7-1.3 от оставшихся кирпичей. Заменяет фиксированный диапазон 8-20с.

### 10. MetricB — композитная метрика эффективности (0-100)
- 45%: Процент уничтоженных кирпичей
- 35%: Скорость прохождения уровня
- 20%: Скорость мяча
- Умножается на штраф за потерянные жизни (экспоненциальный)
- Отображается как "best: XX/100" в HUD

### 11. Thread-Safe Global State
`GameStateContainer` — singleton с RLock, 5 доменами и поддержкой сериализации. Вся физика, AI, логирование и кэширование работают через единый контейнер.

### 12. Отказоустойчивость
- **FallbackMixin**: экстренные движения, когда основная стратегия падает
- **FreezeMonitor**: отслеживание фризов >100ms (предупреждение), >500ms (критично)
- **Rotating file handler**: логи не бесконечные (по числу строк)
- **Async logging handler**: логирование не блокирует игровой цикл

---

## 📂 Структура модулей

```
PyGameBall.py — точка входа
│
├── game_loop_initialization.py
│   ├── Создание Ball, Paddle, набора кирпичей
│   └── Создание AIPlayer (20+ миксинов)
│
├── game_loop_events.py
│   └── Обработка ESC (выход), M (пауза)
│
├── game_loop_physics.py (ФАСАД)
│   ├── game_loop_physics_ball.py → sub-stepping движение мяча
│   ├── game_loop_physics_paddle.py → offset-based bounce
│   ├── game_loop_physics_bricks.py → brick collision + AI learn_from_result()
│   ├── game_loop_physics_loss.py → ball loss + AI learn_from_result()
│   └── game_loop_physics_restart.py → victory → level generation → AI on_game_end()
│
├── game_loop_ai.py
│   └── AI update_game_state() + move_paddle_towards()
│       └── ai/AIPlayer (20+ mixins)
│           ├── trajectory/TrajectoryPredictor → simulate_ball_trajectory()
│           ├── strategy/PaddleMovementStrategy
│           │   ├── paddle_movement_adaptive.py → _set_new_target, _handle_fixed_target
│           │   ├── target_tracker.py → TargetTracker
│           │   └── zone_handler.py → ZoneHandler
│           ├── targeting/ → TargetSelector + PositionCalculator
│           ├── positioning/ → FewBricksOptimizer + CeilingBounceHandler
│           ├── learning/LearningSystem → sklearn KMeans + RandomForest
│           └── ai_player_loop_prevention.py → 11 loop detectors
│
└── game_loop_rendering.py
    └── Отрисовка: фон, paddle, мяч, кирпичи, HUD (счёт, MetricB), AI debug viz
```

---

## 🏆 Чем я горжусь

### Что сделано

1. **Полноценный ИИ, который играет в Arkanoid** — не тривиальная задача. Paddle должен не просто повторять за мячом, а **предсказывать траекторию**, **выбирать стратегию** и **адаптироваться**.

2. **20+ миксинов** — архитектура, которая позволяет разделить 12,000+ строк кода на переиспользуемые, тестируемые модули без единого циркулярного импорта.

3. **11 детекторов зацикливания** — целая наука о том, как paddle может застрять в бесконечном цикле, и как каждый случай детектировать и ломать. Это 1,370 строк чистой логики.

4. **Edge Hit (Гипотеза #19)** — контринтуитивное решение, которое спасло проект. Вместо "ехать в центр" (что гарантирует проигрыш) — "ехать к краю" (что даёт мячу шанс вырваться).

5. **Никаких нейросетей** — это принципиальная позиция. Проект доказывает, что для сложного поведения не нужен deep learning. Достаточно хорошо спроектированной системы правил, физической симуляции и reinforcement-style обучения на sklearn.

6. **Physics-faithful simulation** — траектория предсказывается не формулами, а полной симуляцией. Это дороже по ресурсам, но гарантирует точность.

7. **CHANGE_DIARY.md** — 21 запись развития проекта на русском. Каждая гипотеза, каждый баг, каждое открытие задокументированы. Это энциклопедия того, как делается game AI.

8. **Система тестов** — pytest с conftest.py, моки файловой системы, тесты настроек и моделей.

9. **Логирование** — асинхронное, с ротацией по строкам, с буферизацией. Игра не тормозит от логирования.

10. **Lazy loading sklearn** — тяжелые импорты не влияют на время старта игры.

### Что умеет AI

- Предсказывать траекторию мяча на 500 шагов вперёд
- Выбирать оптимальный кирпич для атаки
- Адаптировать скорость paddle под ситуацию
- Распознавать 11 типов зацикливания и разрывать их
- Обучаться на своих ошибках (weight-based + RandomForest + KMeans)
- Визуализировать свои мысли на экране (цель, траектория, зоны)
- Работать в асинхронном режиме с thread pool
- Сохранять модель обучения между запусками

---

## 🧪 Стек технологий

- **Python 3.12+**
- **Pygame** — игровой движок и рендеринг
- **scikit-learn** — RandomForestClassifier, KMeans
- **NumPy** — численные расчёты
- **Pytest** — тестирование
- **Множественное наследование** — архитектурный паттерн

---

## 📊 Метрики (что отслеживается)

| Метрика | Описание |
|---------|----------|
| MetricB (0-100) | Композитная эффективность: кирпичи + скорость + lives |
| FPS | Частота кадров |
| Frame time | Время обработки кадра (фризы >100ms = warning) |
| Win rate | Статистика побед/поражений |
| Reaction time | Время реакции paddle на вход мяча в separation zone |
| Intercept success | Успешность перехвата мяча |
| Trajectory accuracy | Точность предсказания траектории |
| Cluster diversity | Разнообразие кластеров траекторий |
| Strategy weights | Текущие веса 4 стратегий |
| Success factors | Статистика по скорости, расстоянию, кирпичам |
