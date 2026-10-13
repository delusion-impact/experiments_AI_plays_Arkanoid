# Архитектура AI-системы для авторежима игры Арканоид

## Обзор системы

Система машинного обучения для улучшения авторежима, которая анализирует траекторию мяча и принимает оптимальные решения о позиционировании платформы.

## Компоненты системы

### 1. AIPlayer (Основной класс)

Построен на **паттерне миксинов** — наследует 18+ классов-миксинов:

```
AIPlayer наследует:
- AIPlayerLearningMixin      — обучение на результатах
- AIPlayerMetricsMixin       — метрики ML-системы
- AIPlayerInitMixin          — инициализация и логирование
- AIPlayerUtilsMixin         — вспомогательные методы
- AIPlayerCacheMixin         — кэширование
- AIPlayerTargetCalculationMixin  — расчёт целевой позиции
- AIPlayerTargetFallbackMixin     — запасные стратегии прицеливания
- AIPlayerLoopPreventionMixin     — предотвращение зацикливания
- AIPlayerFallbackMixin           — запасное движение
- AIPlayerMovementHelpersMixin    — вспомогательные методы движения
- AIPlayerStateMixin              — управление состоянием игры
- AIPlayerTargetingMixin          — работа с целями
- AIPlayerTargetingCalculationMixin — расчёт прицеливания
- PositioningMainMixin            — основное позиционирование
- PositioningOptimizationMixin    — оптимизация позиции
- AIPlayerMovementMixin           — движение платформы
- AIPlayerMovementCorePart1Mixin  — основная логика движения (3 этапа)
- AIPlayerDebugVisualizationMixin — отладочная визуализация
- AIPlayerResetMixin              — сброс обучения
```

### 2. TrajectoryPredictor (Предсказание траектории)

- `ai/trajectory/trajectory_prediction.py` — основной класс
- `ai/trajectory/ball_simulation.py` — чистая физика симуляции
- `ai/trajectory/trajectory_cache.py` — кэширование результатов

Три стратегии расчёта точки пересечения с платформой:
1. **Полная симуляция** (500 шагов) — с учётом всех отскоков от кирпичей (≤1 кубик или сложные случаи)
2. **Simple** — линейная проекция со стенами, без кирпичей (ball_speed ≥ 40, кубиков ≥ 10, ball_y < 300)
3. **Ultra-fast** — максимально быстрый расчёт (ball_speed ≥ 50, кубиков ≥ 15, ball_y < 250)

### 3. PositionOptimizer (Оптимизация позиции)

- `ai/positioning/position_optimizer.py` — **passthrough** (возвращает landing_x без изменений)
- `ai/positioning/positioning_main.py` — PositioningMainMixin с реальной логикой прицеливания
- `ai/positioning/positioning_optimization.py` — PositioningOptimizationMixin

Фактическая логика прицеливания реализована в миксинах AIPlayer, а не в PositionOptimizer.

### 4. LearningSystem (Система обучения)

- `ai/learning/learning_core.py` — 870 строк, ядро системы
- `ai/lazy_learning_system.py` — обёртка для ленивой загрузки (Singleton)

**Ленивая загрузка**: LearningSystem загружается только при первом обращении к методам. В конструкторе AIPlayer создаётся `LazyLearningSystem`, которая при первом `__getattr__` импортирует и создаёт экземпляр LearningSystem.

**Загрузка модели**: Асинхронная, в фоновом потоке через `threading.Thread` + `threading.Event`.

**Сохранение**: С троттлингом — не чаще 1 раза в 3 секунды.

**Данные модели** (`ai/models/ai_model.json`):
- `strategy_weights` — веса стратегий (aggressive, conservative, precision, speed)
- `position_preferences` — статистика сегментов поля
- `trajectory_patterns` — паттерны траекторий
- `success_factors` — корреляция факторов
- `historical_performance` — история производительности
- `learning_stats` — статистика итераций
- `model_metrics` — метрики ML-модели
- `paddle_speed_factors` — факторы скорости платформы
- `user_prompt_destruction_control` — пользовательские правила

**ML-модели** (scikit-learn, опционально):
- KMeans — кластеризация траекторий (5 кластеров)
- RandomForestClassifier — предсказание успеха (обучение каждые 100 итераций)

### 5. PerformanceLogger (Логирование производительности)

- `ai/utils/loggers.py` — основная реализация (консолидированный модуль)
- `ai/performance/logging_core.py` — старая реализация (замена)
- `ai/performance_logger.py` — устаревший фасад (реэкспорт)

**Асинхронное логирование**: QueueHandler + QueueListener в отдельном потоке.

Методы:
- `log_action`, `log_game_start`, `log_game_end`
- `log_paddle_movement`, `log_ball_paddle_positions`
- `log_trajectory_prediction`, `log_decision_making`
- `log_performance_metrics`
- `save_session_log`, `save_game_result`

### 6. PerformanceMonitor (Мониторинг производительности)

- `ai/performance_monitor.py` — Singleton
- Метрики: время кадров, hit rate кэша, время расчётов
- `record_metric`, `measure_time`, `record_cache_hit/miss`, `get_statistics`

### 7. ReactionTimeTracker (Время реакции)

- `ai/reaction_time_metrics.py`
- Отслеживает время реакции платформы на изменения траектории
- `on_ball_lost()`, `on_bounce()`, `get_reaction_metrics()`

### 8. TargetingSystem (Система прицеливания)

- `ai/ai_player_models.py` — dataclass
- Содержит: `target_brick`, `optimal_offset`, `successful_hits`, `brick_map`, `brick_coordinates`, `visible_targets`, `hit_patterns`, `trajectory_targets`, `recent_target_positions`
- `TargetSelector` (`ai/targeting/target_selector.py`) — выбор лучшей цели
- `PositionCalculator` (`ai/targeting/position_calculator.py`) — расчёт позиции платформы

### 9. ZoneHandler / SeparationZoneTracker (Зоны)

- `ai/strategy/zone_handler.py` — ZoneHandler
- `ai/ai_player_models.py` — SeparationZoneTracker (dataclass)
- Обработка зоны разделения: однократное движение платформы при входе мяча в зону

### 10. Предотвращение зацикливания (Loop Prevention)

- Реализовано в `AIPlayerLoopPreventionMixin` (`ai/ai_player_loop_prevention.py`) —
  композиция миксинов `loop_tracking`, `loop_detectors_*`, `loop_handlers_*`
- Порог детекции: 80% повторений
- Позиционная стагнация, вертикальные траектории (4 из 5)
- Потолочные отскоки: `_check_ceiling_bounces` (порог `LOOP_MIN_CEILING_BOUNCES=2`)
  и `_check_y_position_loop`; счётчик `ceiling_bounces` определяется по факту
  отскока в `Ball.update()` (`last_bounce_type`/`last_bounce_frame`), а не по
  позиции до апдейта — иначе при скорости ≥ 10 счётчик не растёт
- **Цикл без сбитых блоков**: `_check_bounce_without_brick` — N пустых отскоков
  от платформы из одной точки при неизменном числе блоков (`LOOP_BOUNCE_MIN_REPEATS=3`,
  допуск `LOOP_BOUNCE_X_TOLERANCE=15`); включён настройкой
  `loop_detector_bounce_without_brick`. Обработчик `_handle_confirmed_bounce_loop`
  сдвигает цель на половину ширины платформы, чтобы сменить угол отскока, и
  перекрывает даже `has_aim=True` и защиту финального подлёта
- Альтернативные стратегии: `center_focus`, `edge_focus`, `predictive_targeting`
- **Emergency exit**: принудительное движение к краю с удержанием до 120 кадров
- **Hard penalty**: при пропуске мяча вес стратегии обнуляется

## Режим работы AI

### Training Mode (Режим обучения)

| Параметр | Значение |
|----------|----------|
| **Активация** | Включен по умолчанию |
| **Скорость мяча** | Начальная: BALL_SPEED_DEFAULT (28) |
| **Скорость платформы** | Множитель 0.5-10.0, начальный 2.0 |
| **Обучение** | Активное (адаптация после каждого матча) |
| **Использование данных** | Создаёт и сохраняет модели в `ai/models/ai_model.json` |
| **Перезапуск** | Автоматический после окончания игры |
| **Выход** | Только ESC (с выводом статистики в консоль) |

## Алгоритм работы

### Этап 1: Обновление состояния (update_game_state)

1. Получить текущее состояние игры (позиция мяча, скорость, кубики, платформа)
2. Инвалидировать кэш траектории при изменении состояния мяча
3. Пропустить тяжёлые расчёты если мяч далеко от платформы

### Этап 2: Предсказание траектории

1. TrajectoryPredictor.predict_paddle_intersection — выбор стратегии:
   - ≤1 кубик → полная симуляция с кирпичами
   - Быстрый мяч + много кубиков → Ultra-fast
   - Средняя скорость → Simple
   - Остальное → полная симуляция
2. TrajectoryPredictor.predict_after_bounce_trajectory — траектория после отскока

### Этап 3: Выбор цели и позиционирование

1. Если мяч у потолка (ball_y < 30) → `handle_ceiling_bounce()`
2. Иначе → `_predict_exact_landing_position()`
3. `get_optimal_paddle_position()` → `_calculate_target_position()`:
   - TargetSelector.select_target — выбор лучшей цели
   - Если ≤10 кубиков → точное прицеливание через few_bricks_optimizer
   - Если ≤15 кубиков → тест 9 углов для максимальных разрушений
   - Иначе → стандартный выбор с PositionCalculator

### Этап 4: Предотвращение зацикливания

1. Детекция паттернов (80% повторений)
2. Позиционная стагнация
3. Анализ вертикальных траекторий
4. Цикл платформа↔потолок без сбитых блоков (`_check_bounce_without_brick`)
5. При необходимости: смена стратегии, emergency exit или принудительный сдвиг цели

### Этап 5: Движение платформы

1. ZoneHandler — обработка зоны разделения (однократное движение)
2. `_apply_movement_strategy` (3 этапа):
   - Part1: валидация, правило "не двигаться при dead zone"
   - Part2: обработка зоны разделения, сглаживание
   - Part3: финальное движение с emergency exit
3. `move_paddle_towards` — исполнение движения (возвращает -1, 0, 1)

### Этап 6: Обучение

1. `on_ball_lost()` — обработка промаха (снижение скорости, сброс emergency)
2. `learn_from_result()` — обновление стратегий и статистики
3. LearningSystem.update_strategy — подкрепление/штраф
4. PerformanceLogger.log_action — запись в лог

## Физическая модель

### Предсказание траектории мяча

Система использует **velocity-based симуляцию** (без гравитации, классический Арканоид):

```
x(t+1) = x(t) + vx
y(t+1) = y(t) + vy
```

### Отскок от платформы

```
offset = (bounce_x - paddle_center) / (paddle_width / 2)
offset = clamp(-0.88, 0.88)
new_vx = int(offset * ball_speed)
min_vx = max(2, ball_speed // 2)
if abs(new_vx) < min_vx: new_vx = sign * min_vx
new_vx = clamp(-ball_speed, ball_speed)
new_vy = -ball_speed    # всегда полная скорость вверх
```

### Кастомный JSON Encoder

```
Point: {"x": 100, "y": 200}
pygame.Rect: {"x": 50, "y": 75, "width": 120, "height": 25, "centerx": 110, "centery": 87}
```

## Файловая структура

```
.
├── .docs/                      # Документация
│   └── docs/                   # .md файлы документации
├── .resources/                 # Ресурсы (изображения, звуки)
├── ai/                         # AI система
│   ├── ai_player.py            # Основной класс AIPlayer (миксины)
│   ├── ai_player_*.py          # ~20 файлов миксинов
│   ├── ai_player_models.py     # TargetingSystem, SeparationZoneTracker (dataclasses)
│   ├── async_logging_handler.py # УСТАРЕЛО: фасад → ai/utils/loggers.py
│   ├── async_trajectory_predictor.py  # AsyncTrajectoryPredictor
│   ├── config.py               # AIConfig
│   ├── game_state.py           # GameState, Point dataclasses
│   ├── lazy_learning_system.py # LazyLearningSystem (Singleton с отложенной загрузкой)
│   ├── logging_config.py       # Конфигурация логирования
│   ├── performance_logger.py   # УСТАРЕЛО: фасад → ai/utils/loggers.py
│   ├── performance_monitor.py  # PerformanceMonitor (Singleton)
│   ├── reaction_time_metrics.py # ReactionTimeTracker
│   ├── trajectory_predictor.py # УСТАРЕЛО: proxy → ai/trajectory/
│   ├── learning/               # Система обучения
│   │   ├── learning_core.py    # LearningSystem (870 строк)
│   │   └── learning_interface.py  # Пользовательские промпты
│   ├── trajectory/             # Предсказание траектории
│   │   ├── trajectory_prediction.py  # TrajectoryPredictor (основной)
│   │   ├── ball_simulation.py  # Симуляция физики мяча
│   │   ├── trajectory_cache.py # Кэширование траекторий
│   │   └── trajectory_evaluation.py  # Оценка траекторий
│   ├── positioning/            # Позиционирование
│   │   ├── position_optimizer.py     # PositionOptimizer (passthrough)
│   │   ├── positioning_main.py       # PositioningMainMixin
│   │   ├── positioning_optimization.py  # PositioningOptimizationMixin
│   │   └── ceiling_bounce_handler.py # Логика отскоков от потолка
│   ├── targeting/              # Прицеливание
│   │   ├── target_selector.py  # Выбор целевых блоков
│   │   ├── position_calculator.py   # Расчёт позиции
│   │   └── few_bricks_calculator.py # Оптимизация для малого числа блоков
│   ├── strategy/               # Стратегии движения
│   │   ├── zone_handler.py     # ZoneHandler
│   │   ├── paddle_movement*.py # Движение платформы
│   │   └── target_tracker.py   # TargetTracker
│   ├── metrics/                # Метрики
│   ├── performance/            # Логирование (новая структура)
│   │   ├── logging_core.py     # PerformanceLogger
│   │   └── logging_analytics.py # PerformanceAnalytics
│   ├── utils/
│   │   └── loggers.py          # Консолидированный модуль (AsyncLogger, PerformanceLogger)
│   └── models/
│       └── ai_model.json       # Обученная модель
├── game/                       # Игровой движок
│   ├── PyGameBall.py           # Точка входа
│   ├── game_utils.py           # create_ai_player(), resource_path(), build_bricks()
│   ├── game_config.py          # Конфигурация игры
│   ├── game_models.py          # Ball, Paddle dataclasses
│   ├── game_state_container.py # Глобальное состояние
│   ├── game_loop_*.py          # Цикл игры (рендеринг, физика, события)
│   ├── physics/                # Физика (столкновения, мяч, платформа)
│   └── config/                 # Настройки (game_settings.py, level_settings.py)
├── tests/                      # Тесты
│   ├── ai/                     # Тесты AI
│   │   ├── test_ai_player_*.py
│   │   ├── test_trajectory_predictor.py
│   │   ├── test_performance_logger.py
│   │   └── targeting/
│   └── game/                   # Тесты игры
├── utils/                      # Утилиты
│   ├── build_exe.bat           # Сборка exe
│   ├── create_release.ps1      # Создание релиза
│   ├── run_with_multithreading.bat/sh  # Запуск с многопоточностью
│   └── reset_learning.py       # Сброс обучения
├── pyproject.toml              # Конфигурация проекта
└── README.md                   # Основная документация
```

## Интеграция с игрой

1. **Создание AIPlayer** через `game/game_utils.py:create_ai_player()`:
   ```python
   from game.game_utils import create_ai_player
   ai_player = create_ai_player(SCREEN_WIDTH, SCREEN_HEIGHT, debug_mode=True)
   ```
   - Многопоточность включена по умолчанию (`AI_USE_ASYNC_TRAJECTORY=true`)
   - 2 потока по умолчанию (`AI_ASYNC_MAX_WORKERS=2`)

2. **Обновление состояния на каждом кадре**:
   ```python
   ai_player.update_game_state(ball, paddle, bricks, score, start_time)
   ```

3. **Получение оптимальной позиции**:
   ```python
   optimal_x = ai_player.get_optimal_paddle_position()
   ```

4. **Движение платформы**:
   ```python
   movement = ai_player._apply_movement_strategy(current_x, optimal_x, paddle_speed)
   ```

## Метрики производительности

- **Vertical hits**: 0/1678 (0%)
- **Loop detection**: порог 80% + позиционная стагнация + vertical trajectory analysis
- **Emergency exit**: принудительный выход из цикла с удержанием до 120 кадров
- **Hard penalty**: при пропуске мяча вес стратегии = 0
- **Paddle speed**: адаптивный множитель 0.5-10.0, снижение при промахах
- **Targeting**: ≤10 блоков → точное прицеливание, ≤15 → тест 9 углов
