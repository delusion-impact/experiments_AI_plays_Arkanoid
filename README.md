# AI plays Arkanoid

Игра Арканоид с авторежимом на основе машинного обучения.

## 🚀 Быстрый старт

1. **Установка зависимостей:**
   ```bat
   install_dependencies.bat
   ```

2. **Запуск игры:**
   ```bat
   .venv\Scripts\activate.bat
   python game\PyGameBall.py
   ```

   Или без активации:
   ```bat
   .venv\Scripts\python.exe game\PyGameBall.py
   ```

## 📋 Требования

- Python 3.15+
- Зависимости: pygame, numpy, scikit-learn, pyglet, pillow

## 📁 Структура проекта

### AI система (`ai/`)

Полноценная система искусственного интеллекта для игры в Арканоид:

- **Основные модули игрока:**
  - [`ai_player.py`](ai/ai_player.py) — главный класс AI-игрока (композиция миксинов)
  - [`ai_player_protocol.py`](ai/ai_player_protocol.py) — протокол AIPlayer
  - [`ai_player_init.py`](ai/ai_player_init.py) — миксин инициализации
  - [`ai_player_state.py`](ai/ai_player_state.py) — миксин управления состоянием
  - [`ai_player_reset.py`](ai/ai_player_reset.py) — миксин сброса состояния

- **Предсказание траекторий:**
  - [`ai/trajectory/`](ai/trajectory/) — пакет предсказания траекторий:
    - [`trajectory_prediction.py`](ai/trajectory/trajectory_prediction.py) — основной класс TrajectoryPredictor
    - [`trajectory_predictor.py`](ai/trajectory/trajectory_predictor.py) — предсказатель
    - [`trajectory_simulation.py`](ai/trajectory/trajectory_simulation.py) — симулятор
    - [`trajectory_bounce.py`](ai/trajectory/trajectory_bounce.py) — расчёт отскоков
    - [`trajectory_cache.py`](ai/trajectory/trajectory_cache.py) — кэширование
    - [`trajectory_evaluation.py`](ai/trajectory/trajectory_evaluation.py) — оценка эффективности
  - [`async_trajectory_predictor.py`](ai/async_trajectory_predictor.py) — асинхронное предсказание

- **Стратегии движения:**
  - [`ai/strategy/`](ai/strategy/) — пакет стратегий:
    - [`paddle_movement.py`](ai/strategy/paddle_movement.py) — основное движение
    - [`paddle_movement_adaptive.py`](ai/strategy/paddle_movement_adaptive.py) — адаптивное движение
    - [`paddle_movement_core.py`](ai/strategy/paddle_movement_core.py) — ядро движения
    - [`paddle_movement_fallback.py`](ai/strategy/paddle_movement_fallback.py) — fallback
    - [`paddle_movement_validation.py`](ai/strategy/paddle_movement_validation.py) — валидация
    - [`strategies.py`](ai/strategy/strategies.py) — стратегии (Aggressive, Conservative)
    - [`paddle_fixed.py`](ai/strategy/paddle_fixed.py) — зафиксированная цель
    - [`target_tracker.py`](ai/strategy/target_tracker.py) — отслеживание цели
    - [`zone_handler.py`](ai/strategy/zone_handler.py) — обработчик зон

- **Выбор цели:**
  - [`ai/targeting/`](ai/targeting/) — пакет выбора цели:
    - [`position_calculator.py`](ai/targeting/position_calculator.py) — расчёт позиций
    - [`target_calculation.py`](ai/targeting/target_calculation.py) — расчёт цели
    - [`target_selector.py`](ai/targeting/target_selector.py) — выбор кирпичей
    - [`targeting_main.py`](ai/targeting/targeting_main.py) — главный миксин
    - [`target_fallback.py`](ai/targeting/target_fallback.py) — fallback логика

- **Оптимизация позиционирования:**
  - [`ai/positioning/`](ai/positioning/) — пакет позиционирования:
    - [`positioning_main.py`](ai/positioning/positioning_main.py) — главный миксин
    - [`positioning_optimization.py`](ai/positioning/positioning_optimization.py) — оптимизация
    - [`position_optimizer.py`](ai/positioning/position_optimizer.py) — оптимизатор

- **Метрики и производительность:**
  - [`ai/metrics/`](ai/metrics/) — пакет метрик:
    - [`reaction_metrics.py`](ai/metrics/reaction_metrics.py) — метрики реакции
    - [`performance_metrics.py`](ai/metrics/performance_metrics.py) — аналитика
  - [`ai/performance/`](ai/performance/) — пакет логирования:
    - [`logging_core.py`](ai/performance/logging_core.py) — основное логирование
    - [`logging_analytics.py`](ai/performance/logging_analytics.py) — аналитика
  - [`performance_monitor.py`](ai/performance_monitor.py) — мониторинг
  - [`config.py`](ai/config.py) — конфигурация зон и параметров

- **Утилиты и инструменты:**
  - [`ai/utils/`](ai/utils/) — AI-специфичные логгеры
  - [`ai_player_cache.py`](ai/ai_player_cache.py) — кэширование
  - [`ai_player_loop_prevention.py`](ai/ai_player_loop_prevention.py) — предотвращение циклов
  - [`ai_player_debug_visualization.py`](ai/ai_player_debug_visualization.py) — визуализация
  - [`exceptions.py`](ai/exceptions.py) — кастомные исключения
  - [`game_state.py`](ai/game_state.py) — состояние игры
  - [`debug_logger.py`](ai/debug_logger.py) — отладочное логирование

- **Анализ:**
  - *инструменты анализа находятся в ai/analyze_ball_loss.py*

### Игровой движок (`game/`)

- [`PyGameBall.py`](game/PyGameBall.py) — главный файл игры
- **Модули физики:**
  - [`game/physics/`](game/physics/) — пакет физики:
    - [`brick_collisions.py`](game/physics/brick_collisions.py) — столкновения с кирпичами
    - [`game_state_loss.py`](game/physics/game_state_loss.py) — состояние потери
    - [`game_state_restart.py`](game/physics/game_state_restart.py) — рестарт
    - *victory check — победа
    - [`__init__.py`](game/physics/__init__.py) — фасад физики
- [`game_loop_ai.py`](game/game_loop_ai.py) — AI интеграция
- [`game_loop_events.py`](game/game_loop_events.py) — обработка событий
- [`game_loop_initialization.py`](game/game_loop_initialization.py) — инициализация
- [`game_loop_rendering.py`](game/game_loop_rendering.py) — отрисовка
- [`settings.py`](game/settings.py) — настройки
- [`game_config.py`](game/game_config.py) — конфигурация
- [`game_models.py`](game/game_models.py) — игровые модели
- [`level_generator.py`](game/level_generator.py) — генерация уровней
- [`game_rendering.py`](game/game_rendering.py) — рендеринг

### Тесты (`tests/`)

- `tests/ai/` — тесты AI системы
- `tests/game/` — тесты игрового движка
- `tests/utils/` — тесты утилит

Запуск тестов:
```bat
.venv\Scripts\activate.bat
pytest tests/ -v --tb=short
```

### Утилиты (`utils/`)

- *поиск неиспользуемых импортов — планируется*
- `reset_learning.py` — сброс обучения
- `build_exe.bat` — сборка в исполняемый файл
- Скрипты для многопоточности: `run_with_multithreading.bat`, `run_with_multithreading.sh`

### Утилиты AI (`ai/utils/`)

- `loggers.py` — AI-специфичные логгеры (AsyncLogger, PerformanceLogger)

### Документация (`.docs/docs/`)

- `AI_ARCHITECTURE.md` — архитектура ИИ
- `AI_ARCHITECTURE_DIAGRAM.md` — диаграмма архитектуры ИИ
- `MULTITHREADING_GUIDE.md` — руководство по многопоточности
- `TRAJECTORY_CLUSTERING_AND_METRICS.md` — кластеризация траекторий
- `ASYNC_LOGGING_IMPLEMENTATION.md` — реализация асинхронного логирования
- `CHANGE_DIARY.md` — дневник изменений
- `ai_training_data_usage.md` — использование данных обучения

## 🧪 Тесты

```bat
.venv\Scripts\activate.bat
pytest tests/ -v --tb=short
```

## 📚 Документация

- [Архитектура AI](.docs/docs/AI_ARCHITECTURE.md)
- [Диаграмма архитектуры AI](.docs/docs/AI_ARCHITECTURE_DIAGRAM.md)
- [Многопоточность](.docs/docs/MULTITHREADING_GUIDE.md)
- [Кластеризация траекторий и метрики](.docs/docs/TRAJECTORY_CLUSTERING_AND_METRICS.md)
- [Асинхронное логирование](.docs/docs/ASYNC_LOGGING_IMPLEMENTATION.md)
- [Дневник изменений](.docs/docs/CHANGE_DIARY.md)

## 🔧 Конфигурация

Основные настройки в `game/settings.py`:
- Размеры экрана и ракетки
- Параметры AI
- Настройки обучения

Скорость мяча хранится только в `game/game_config.py`:
- `BALL_SPEED_DEFAULT` — стартовая скорость
- `BALL_SPEED_MIN` / `BALL_SPEED_MAX` — границы; `BALL_SPEED_MAX` также потолок разгона AI

Детекторы зацикливания включаются в `game/settings.json` (`loop_detection_enabled` — общий выключатель):

| Ключ | Что ловит |
|------|-----------|
| `loop_detector_big_swing` | Большие маятники платформы |
| `loop_detector_movement_pattern` | Повторяющиеся паттерны движения |
| `loop_detector_small_oscillations` | Мелкие колебания |
| `loop_detector_corner_oscillator` | Осциллятор в углу |
| `loop_detector_vertical_trajectories` | Вертикальные траектории мяча |
| `loop_detector_ceiling_bounces` | Повторные отскоки от потолка |
| `loop_detector_y_position_loop` | Цикл по позиции Y мяча |
| `loop_detector_vertical_bounce_loop` | Вертикальный цикл отскоков |
| `loop_detector_no_brick_hit_timeout` | Таймаут без сбитых блоков |
| `loop_detector_paddle_oscillation` | Осцилляция платформы |
| `loop_detector_bounce_without_brick` | Цикл платформа↔потолок без сбитых блоков |

`emergency_loop_exit_enabled` разрешает принудительный выход (сдвиг цели) при обнаружении петли.

Приоритет источников настроек (введён поведение):

- 1) Системные переменные окружения / CLI (высший приоритет)
  - Переменные окружения: `GAME_DELETE_AI_LOGS_ON_START`, `GAME_MUSIC_ON_START`, `GAME_SETTINGS_VERSION`
  - CLI: рекомендуется парсить аргументы и передавать в `SettingsManager(cli_args=...)`
- 2) `game/settings.json` (постоянный файл настроек)
- 3) Кодовые дефолты в `game/game_config.py` / `SettingsConstants` (используются при отсутствии файлов/переменных)

Пример использования переменной окружения (PowerShell):
```powershell
.venv\Scripts\python.exe -c "import os; os.environ['GAME_MUSIC_ON_START']='1'; from game.config.game_settings import SettingsManager; print(SettingsManager(lazy_load=True).settings)"
```

Пример передачи CLI-аргументов в коде (рекомендуется):
```python
from argparse import ArgumentParser
from game.config.game_settings import SettingsManager

parser = ArgumentParser()
parser.add_argument('--music-on-start', action='store_true')
args = parser.parse_args()
cli_overrides = {}
if args.music_on_start:
    cli_overrides['music_on_start'] = True
settings_manager = SettingsManager(cli_args=cli_overrides)
```

## 📊 Возможности AI

- Предсказание траектории мяча с использованием ML
- Адаптивное позиционирование ракетки
- Предотвращение зацикливания движения
- Асинхронная обработка для повышения производительности
- Система обучения на основе истории игр
- Кэширование вычислений
- Мониторинг производительности в реальном времени
- **Метрики времени реакции** — точное измерение времени реакции AI с использованием pygame time
- **Обработка матчей** — анализ и обработка результатов игровых сессий
- **Визуализация отладки** — инструменты для визуальной отладки поведения AI
- **Система зон** — продвинутое позиционирование на основе зон


## 📏 Метрика эффективности `best`

Это комплексная нормализованная метрика оценки качества игры ИИ из файла [`ai/metrics/metric_b.py`](ai/metrics/metric_b.py).

✅ **ЧЕМ БОЛЬШЕ ЗНАЧЕНИЕ - ТЕМ ЛУЧШЕ**

Диапазон значений всегда от `0.0` до `100.0` баллов:

| Значение | Оценка производительности ИИ |
|---|---|
| **90-100** | ✨ Идеально, максимально возможный результат |
| **70-89** | 🟢 Отлично, очень хороший уровень игры |
| **50-69** | 🟡 Нормально, средний результат |
| **30-49** | 🟠 Плохо, есть серьезные проблемы в алгоритме |
| **0-29** | 🔴 Очень плохо, критические ошибки |

### Формула расчета с весами:
- **45%** - Процент разбитых кирпичей
- **35%** - Скорость прохождения уровня (чем быстрее - тем лучше)
- **20%** - Средняя скорость мяча (чем быстрее играл ИИ - тем лучше)
- ✖️  Штраф за потерянные мячи (экспоненциальный, каждая потеря снимает ~14% от итогового балла)
- ✖️  Коэффициент сложности уровня

Максимальное значение `100` достижимо только при идеальной игре: все кирпичи разбиты, ни одного потерянного мяча, уровень пройден за минимально возможное время при максимальной скорости мяча.

## 🛠️ Последние изменения

### v2.3.164 (2026-10-14) — Детекция цикла «платформа ↔ потолок» без прогресса

Итог сессии: **109 игр, 109 побед, винрейт 100%** без потери мяча и без
застреваний.

Три корневые причины, из-за которых в цикле «платформа → потолок → та же
точка платформы» не срабатывал ни один детектор:

- **Счётчик потолочных отскоков не накапливался** ([`game/game_loop_physics_ball.py`](game/game_loop_physics_ball.py)).
  Признак `ball_was_at_top = ball.rect.top <= 0 and ball.vel_y < 0` вычислялся
  **до** `Ball.update()`; при скорости мяча ≥ 10 он за кадр смещается на 8px и
  перескакивает это состояние, поэтому `ceiling_bounces` оставался `0`, а
  потолочные детекторы молчали. Теперь отскок определяется по факту из самого
  `Ball.update()` (`last_bounce_type`/`last_bounce_frame`) — надёжно при любой
  скорости.
- **Таймаут «мяч не бьёт блоки» был недостижим** ([`ai/loop_detectors_timeout.py`](ai/loop_detectors_timeout.py)).
  Блок `PRE-TIMEOUT HOLD` каждые 3с сбрасывал `last_brick_hit_time`, тогда как
  `detected` требует `adaptive_timeout` (до 15с) — таймер обнулялся раньше, чем
  мог сработать. Часы больше не перематываются, для предупреждения заведён
  отдельный троттл.
- **Прицел ошибочно считался продуктивным** ([`ai/loop_detectors_trajectory.py`](ai/loop_detectors_trajectory.py),
  [`ai/loop_handlers_core.py`](ai/loop_handlers_core.py), [`game/game_loop_ai.py`](game/game_loop_ai.py)).
  Evaluator может вернуть `has_aim=True`, хотя мяч раз за разом возвращается в
  ту же точку платформы, не сбивая блоков, а штатная анти-луп-подмена
  подавлялась при `has_aim`. Добавлен детектор `_check_bounce_without_brick`
  (N пустых отскоков из одной точки при неизменном числе блоков) и обработчик
  `_handle_confirmed_bounce_loop`, который сдвигает цель на половину ширины
  платформы (меняет угол отскока). Подтверждённый цикл теперь перекрывает и
  прицел, и защиту финального подлёта.

Новая настройка `loop_detector_bounce_without_brick` (в `game/settings.json`,
валидаторе, менеджере и тестовых фикстурах).

Проверки: `565 passed` (единственный fail — намеренная правка скорости мяча
для эксперимента), pyright 0 ошибок, headless-прогон показал рост
`ceiling_bounces` и срабатывание потолочных детекторов.

### v2.3.163 (2026-09-23) — Анти-луп снова работает в реальном цикле

- **Анти-луп подключён к `update_ai_paddle_movement`** ([`game/game_loop_ai.py`](game/game_loop_ai.py)): `_run_loop_prevention()` вызывает `_change_strategy_if_looping()` каждый кадр (раньше цепочка была мёртвой), `_apply_loop_exit_target()` подменяет цель на `emergency_target_position`/`loop_exit_offset`, `_track_loop_history()` кормит истории детекторов, `_tick_emergency_exit()` отсчитывает hold и снимает флаг.
- **Починено накопление `ceiling_bounces`** — счётчик больше не обнуляется каждый кадр ([`game_loop_physics_ball.py`](game/game_loop_physics_ball.py), [`game_loop_physics_bricks.py`](game/game_loop_physics_bricks.py)); сбрасывается только при попадании в блок. `_check_ceiling_bounces` (порог 2) и `_check_y_position_loop` (порог 1) снова могут сработать.
- **Emergency в ветках fixed/new target** уже был реализован: `_handle_fixed_target` → `_check_emergency_exit_active`, `_set_new_target` → проверка emergency.
- **Проверки:** `tests/ai` — 449 passed; `tests/game` — 91 passed (1 известный несвязанный failure: `test_ball_config`, `BALL_SPEED_DEFAULT==100` vs 30).

### v2.3.162 (2026-09-23) — Фикс путей AI, HUD и статическая типизация

**Исправления:**
- **Путь модели и аналитики AI** — дублированные `get_ai_directory()` в `ai/learning/learning_core.py`, `ai/utils/loggers_async.py` и `ai/performance/logging_core_utils.py` вычисляли корень проекта на уровень глубже и возвращали `ai/ai/...`. Из-за этого модель сохранялась в `ai/ai/models/ai_model.json` (ошибка `[Errno 22] Invalid argument`), а `ai/models/ai_model.json` не обновлялся. Теперь все реализации делегируют в единую `ai/platform_utils.get_ai_directory`.
- **Блокировка основного цикла** — устранён критический риск при синхронном логировании.
- **Траектория и движение платформы** — исправлены краевые случаи оценки траектории, подавлено колебание перенацеливания.

**Изменения:**
- **HUD игры** — строка статуса теперь `games | best | intercept | balls left | speed` (английские подписи вместо `жизни`/`скорость`): [`game/game_rendering.py`](game/game_rendering.py).
- **Строгая типизация** — включены pyright/mypy (strict), исправлены ошибки типов.
- **Кэш траекторий по хэшу состояния** — `TrajectoryCache.create_state_hash()` (blake2b от мяча, платформы и полной раскладки блоков) входит в ключи `trajectory`/`intersection`/`after_bounce`; разная раскладка при равном числе блоков больше не даёт устаревший кэш.
- **NumPy-векторизация** — новый `ai/trajectory/brick_utils.py` (`BrickSimulation`): границы блоков в NumPy-массивах, векторная проверка попадания и маска «живых» блоков вместо копирования списка и `list.remove()`; применено в `ball_simulation.py` и `trajectory_simulation_functions.py`.
- **Единый источник скорости мяча** — `BALL_SPEED_DEFAULT/MIN/MAX` только в `game/game_config.py`; удалён `ball_speed` из `game/settings.json` и весь plumbing (`get/set_ball_speed`, `validate_ball_speed`, env `GAME_BALL_SPEED`, CLI-ключ), убраны устаревшие хардкоды лимита 30 в AI (потолок разгона — `BALL_SPEED_MAX`), вызывающие переведены на `BALL_SPEED_DEFAULT`, тесты и README обновлены.
- **Генерация уровней** — интеграция `LevelSettingsManager` и генерация по уровню сложности.
- **Физика отскока** — переход с зонной модели на угловую.
- **Рефакторинг** — удалён мёртвый код, `settings_manager` пробрасывается в генератор уровней.

### v1.9.0 (2026-06-07) — Векторная визуализация и фикс статистики

**Векторная визуализация:**
- `CTRL` — переключение отображения векторов траектории и прицеливания
- Легенда векторов внизу экрана при активном отображении
- Статус `Vectors: ON/OFF` в debug-панели AI
- Поле `show_vectors` в `GameState` контейнере

**Фикс статистики:**
- Console summary больше не использует `BRICK_ROWS * BRICK_COLS` (50)
- Счёт показывается относительно реального количества блоков в уровне (например `5/5`)
- Исправлена гонка потоков: `_console_total_bricks_in_level` сохраняется ДО запуска треда

### v1.8.0 (2026-05-30) — Полный рефакторинг прицеливания

**Ключевой результат:** 100% винрейт в тестах (18+ игр подряд), ни одной потери мяча.

**Исправления системы прицеливания (brick aiming):**

- **`delta_y` в offset_calculations.py** — `brick_y - paddle_y` заменён на `paddle_y - brick_y`. Блоки всегда выше платформы → `delta_y` был отрицателен → offset всегда 0.0. Brick aiming не работал для всех режимов.
- **URGENT threshold 20→5 в target_calculation.py** — порог 20 кадров блокировал brick aiming на ВЕСЬ полёт мяча при скорости ≥16. При пороге 5 кадров прицеливание активно почти весь полёт.
- **Bounds-check в few_bricks модулях** — `brick_x = Rect.x` (левый край), но проверка `brick_x ± width/2` трактовала его как центр. Правая половина кирпичей не детектировалась.
- **Stability check 30→5px** — `_set_new_target` перезаписывал brick-aimed позицию (сдвиг ~20px) из-за порога 30px. Снижение до 5px.
- **WALL ESCAPE** — при paddle у стены и ≤15 блоках принудительно отодвигает платформу к ближайшему блоку.

**Система предотвращения циклов (loop prevention):**

- **PRE-TIMEOUT HOLD** — при 3с без попадания по блокам paddle фиксируется у текущей позиции мяча на 20 кадров, ломая цикл ДО emergency exit.
- **Emergency target: ball_x** — вместо фиксированного `center±80px` paddle направляется к текущему X мяча.
- **Loop exit cooldown 30→300 кадров** — предотвращает множественные emergency exit подряд (терялись 3 жизни за 1.5с).
- **Guard direction fix** — `ball.vel_x = offset * speed` → guard сохраняет знак offset (а не перезаписывал к центру экрана).
- **Сброс target в центр при рестарте уровня** — предотвращает потерю мяча на старте из-за paddle на позиции с предыдущего раунда.

**Визуальные исправления:**

- `[GAME RESTART] Кирпичей: N` теперь показывает актуальное количество из `current_game_state` (не 0 после победы).

**Детекторы циклов:** paddle_oscillation, no_brick_hit_timeout, vertical_trajectories, big_swing — работают, сообщения выводятся.

### v1.6.0 (2026-03-11)

- **Консолидация логгеров/метрик**:
  - [`ai/utils/loggers.py`](ai/utils/loggers.py) — AI-специфичные классы AsyncLogger и PerformanceLogger
  - [`ai/utils/__init__.py`](ai/utils/__init__.py) — пакет утилит AI
- **Упрощение тестов** — рефакторинг тестов движения:
  - [`tests/ai/test_ai_player_movement.py`](tests/ai/test_ai_player_movement.py) — объединены тесты из part1, part2, part3
  - Добавлены fixtures и `@pytest.mark.parametrize` для параметризации
  - Используется `importlib.import_module()` для динамической загрузки модулей
- **Обратная совместимость** — старые файлы реэкспортируют из новых модулей:
  - [`ai/async_logging_handler.py`](ai/async_logging_handler.py)
  - [`ai/buffered_logger.py`](ai/buffered_logger.py)
  - [`ai/performance_logger.py`](ai/performance_logger.py)
  - [`ai/reaction_time_metrics.py`](ai/reaction_time_metrics.py)

### v1.5.2 (2026-03-11)

- **Исправление импортов** — исправлены неправильные импорты после рефакторинга модуля learning:
  - `ai/learning_system.py` → `ai/learning/` (пакет)
  - Обновлены импорты в `ai_player.py`, `lazy_learning_system.py`, `paddle_movement.py` и других модулях
  - Игра успешно запускается без ошибок

### v1.5.1 (2026-03-11)

- **Рефакторинг физики** — большой модуль `game_loop_physics.py` разбит на несколько логических модулей (`game_loop_physics_ball.py`, `game_loop_physics_paddle.py`, `game_loop_physics_bricks.py`, `game_loop_physics_loss.py`, `game_loop_physics_restart.py`) с фасадом `game_loop_physics.py` для совместимости и удобства анализа.

### v1.5.0 (2026-03-10)

- **Исправление измерения времени реакции** — заменено `time.time()` на `pygame.time.get_ticks()` для более точного измерения времени реакции AI
- **Рефакторинг AI модели** — улучшена архитектура модели машинного обучения
- **Обновление игровых циклов** — оптимизирована работа game loops
- **Новая система метрик времени реакции** — добавлен модуль [`reaction_time_metrics.py`](ai/reaction_time_metrics.py) для точного трекинга времени реакции
- **Генератор уровней** — расширена функциональность [`level_generator.py`](game/level_generator.py)
- **Обработка матчей** — добавлена система анализа результатов игр
- **Визуализация отладки** — улучшены инструменты визуализации в [`ai_player_debug_visualization.py`](ai/ai_player_debug_visualization.py)
- **Оптимизация позиционирования** — обновлены алгоритмы позиционирования
- **Предотвращение зацикливания** — улучшена система предотвращения зацикливания в [`ai_player_loop_prevention.py`](ai/ai_player_loop_prevention.py)
- **Система зон** — добавлена система зон для продвинутого позиционирования

### v1.4.0 (ранее)

- Интеграция mypy и pyright для статического анализа
- Оптимизация зависимостей в скриптах запуска
- Очистка неиспользуемых импортов

## 📸 Скриншоты

### Основное окно игры

![Основное окно](.resources/window.png)

Игра на скорости 200

![Основное окно](.resources/window_game_speed%20_200.gif)

### Рабочие моменты

![win_lol_0](.resources/win_lol_0.png)
![win_lol_1](.resources/win_lol_1.png)
![win_lol_2](.resources/win_lol_2.png)
![win_lol_3](.resources/win_lol_3.png)
![win_lol_4](.resources/win_lol_4.png)
![win_lol_5](.resources/win_lol_5.png)

## 🎮 Управление

- Игра запускается в авторежиме AI по умолчанию
- `ESC` — выход из игры
- `M` — включение/выключение музыки
- `SPACE` — флаг нежелательного поведения (диагностика траектории в лог)
- `CTRL` — показать/скрыть векторы траектории и прицеливания

### Легенда векторов (отображаются внизу экрана при `CTRL`)

| Цвет | Что означает |
|------|-------------|
| Зелёные точки | Предсказанный путь мяча до платформы |
| Бирюзовые точки | Путь мяча после отскока от платформы |
| Красная точка | Точка пересечения траектории с платформой |
| Жёлтая точка | Точка приземления на платформу |
| Бирюзовая стрелка | Угол отскока при текущей позиции платформы |
| Зелёные стрелки | Векторы прицеливания до всех блоков |
| Красная стрелка | Выбранный блок для атаки |

## Структура

[![Architecture diagram of delusion-impact/experiments_ai_plays_arkanoid](https://gitdiagram.com/delusion-impact/experiments_ai_plays_arkanoid/diagram.png)](https://gitdiagram.com/delusion-impact/experiments_ai_plays_arkanoid?utm_source=readme&utm_medium=picture)

