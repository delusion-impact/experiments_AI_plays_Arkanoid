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

- Python 3.11+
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
  - [`ai/analysis/`](ai/analysis/) — инструменты анализа
  - [`ai/models/`](ai/models/) — обученные модели

### Игровой движок (`game/`)

- [`PyGameBall.py`](game/PyGameBall.py) — главный файл игры
- **Модули физики:**
  - [`game/physics/`](game/physics/) — пакет физики:
    - [`brick_collisions.py`](game/physics/brick_collisions.py) — столкновения с кирпичами
    - [`game_state_loss.py`](game/physics/game_state_loss.py) — состояние потери
    - [`game_state_restart.py`](game/physics/game_state_restart.py) — рестарт
    - [`game_state_victory.py`](game/physics/game_state_victory.py) — победа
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

- `logging.py` — консолидированный модуль логирования и метрик
- `find_unused_imports.py` — поиск неиспользуемых импортов
- `reset_learning.py` — сброс обучения
- `build_exe.bat` — сборка в исполняемый файл
- Скрипты для многопоточности: `run_with_multithreading.bat`, `run_with_multithreading.sh`
- `dupa.py` — генерация визуализации зависимостей проекта

## 📈 Визуализация проекта

![Block Cloud](.resources/blockcloud.png)

Визуализация связей между модулями проекта, сгенерированная модулем [`dupa.py`](utils/dupa.py).

### Утилиты AI (`ai/utils/`)

- `loggers.py` — AI-специфичные логгеры (AsyncLogger, PerformanceLogger)

### Документация (`docs/`)

- `PROJECT_STRUCTURE.md` — подробная структура
- `AI_ARCHITECTURE.md` — архитектура ИИ
- `MULTITHREADING_GUIDE.md` — руководство по многопоточности
- `docs/reports/` — различные отчёты и анализы

## 🧪 Тесты

```bat
.venv\Scripts\activate.bat
pytest tests/ -v --tb=short
```

## 📚 Документация

- [Структура проекта](.docs/docs/PROJECT_STRUCTURE.md)
- [Архитектура AI](.docs/docs/AI_ARCHITECTURE.md)
- [Диаграмма архитектуры AI](.docs/docs/AI_ARCHITECTURE_DIAGRAM.md)
- [Многопоточность](.docs/docs/MULTITHREADING_GUIDE.md)
- [Руководство по сбросу обучения](.docs/docs/RESET_LEARNING_GUIDE.md)
- [Кластеризация траекторий и метрики](.docs/docs/TRAJECTORY_CLUSTERING_AND_METRICS.md)
- [Метрики времени реакции](.docs/docs/REACTION_TIME_METRICS_IMPLEMENTATION.md)

## 🔧 Конфигурация

Основные настройки в `game/settings.py`:
- Размеры экрана и ракетки
- Скорость мяча
- Параметры AI
- Настройки обучения

Приоритет источников настроек (введён поведение):

- 1) Системные переменные окружения / CLI (высший приоритет)
  - Переменные окружения: `GAME_BALL_SPEED`, `GAME_DELETE_AI_LOGS_ON_START`, `GAME_MUSIC_ON_START`, `GAME_SETTINGS_VERSION`
  - CLI: рекомендуется парсить аргументы и передавать в `SettingsManager(cli_args=...)`
- 2) `game/settings.json` (постоянный файл настроек)
- 3) Кодовые дефолты в `game/game_config.py` / `SettingsConstants` (используются при отсутствии файлов/переменных)

Пример использования переменной окружения (PowerShell):
```powershell
.venv\Scripts\python.exe -c "import os; os.environ['GAME_BALL_SPEED']='9'; from game.config.game_settings import SettingsManager; print(SettingsManager(lazy_load=True).settings)"
```

Пример передачи CLI-аргументов в коде (рекомендуется):
```python
from argparse import ArgumentParser
from game.config.game_settings import SettingsManager

parser = ArgumentParser()
parser.add_argument('--ball-speed', type=int)
args = parser.parse_args()
cli_overrides = {}
if args.ball_speed is not None:
    cli_overrides['ball_speed'] = args.ball_speed
settings_manager = SettingsManager(cli_args=cli_overrides)
```

## 📊 Возможности AI

![AI HAS NO Capabilities](.resources/5000.png)
![AI HAS NO Capabilities](.resources/no_error.png)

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

### v1.7.0 (2026-04-05)

- **Реструктуризация AI системы** — масштабный рефакторинг AI под новую модульную архитектуру:
  - Создан пакет [`ai/targeting/`](ai/targeting/) — модули выбора цели:
    - [`position_calculator.py`](ai/targeting/position_calculator.py) — расчёт позиций платформы
    - [`target_calculation.py`](ai/targeting/target_calculation.py) — расчёт целевой позиции
    - [`target_selector.py`](ai/targeting/target_selector.py) — выбор целевых кирпичей
    - [`targeting_main.py`](ai/targeting/targeting_main.py) — главный миксин прицеливания
    - [`targeting_calculation.py`](ai/targeting/targeting_calculation.py) — основной расчёт
    - [`target_fallback.py`](ai/targeting/target_fallback.py) — fallback логика
  - Создан пакет [`ai/strategy/`](ai/strategy/) — стратегии игры:
    - [`paddle_movement.py`](ai/strategy/paddle_movement.py) — основное движение
    - [`paddle_movement_adaptive.py`](ai/strategy/paddle_movement_adaptive.py) — адаптивное движение
    - [`paddle_movement_core.py`](ai/strategy/paddle_movement_core.py) — ядро движения
    - [`paddle_movement_fallback.py`](ai/strategy/paddle_movement_fallback.py) — fallback движения
    - [`paddle_movement_validation.py`](ai/strategy/paddle_movement_validation.py) — валидация движения
    - [`paddle_fixed.py`](ai/strategy/paddle_fixed.py) — зафиксированная цель
    - [`target_tracker.py`](ai/strategy/target_tracker.py) — отслеживание цели
    - [`strategies.py`](ai/strategy/strategies.py) — стратегии (Aggressive, Conservative)
    - [`paddle_target.py`](ai/strategy/paddle_target.py) — установка цели
  - Создан пакет [`ai/trajectory/`](ai/trajectory/) — предсказание траекторий:
    - [`trajectory_prediction.py`](ai/trajectory/trajectory_prediction.py) — основной класс
    - [`trajectory_predictor.py`](ai/trajectory/trajectory_predictor.py) — предсказатель
    - [`trajectory_simulation.py`](ai/trajectory/trajectory_simulation.py) — симулятор
    - [`trajectory_bounce.py`](ai/trajectory/trajectory_bounce.py) — расчёт отскоков
    - [`trajectory_cache.py`](ai/trajectory/trajectory_cache.py) — кэширование
    - [`trajectory_evaluation.py`](ai/trajectory/trajectory_evaluation.py) — оценка эффективности
  - Создан пакет [`ai/positioning/`](ai/positioning/) — оптимизация позиционирования:
    - [`positioning_main.py`](ai/positioning/positioning_main.py) — главный миксин
    - [`positioning_optimization.py`](ai/positioning/positioning_optimization.py) — оптимизация
    - [`position_optimizer.py`](ai/positioning/position_optimizer.py) — оптимизатор позиций
  - Создан пакет [`ai/metrics/`](ai/metrics/) — метрики:
    - [`reaction_metrics.py`](ai/metrics/reaction_metrics.py) — метрики реакции
    - [`performance_metrics.py`](ai/metrics/performance_metrics.py) — метрики производительности
  - Создан пакет [`ai/performance/`](ai/performance/) — логирование и аналитика:
    - [`logging_core.py`](ai/performance/logging_core.py) — основ��ое логирование
    - [`logging_analytics.py`](ai/performance/logging_analytics.py) — аналитика
  - **Новые миксины для AIPlayer** — множество специализированных миксинов:
    - [`ai_player_init.py`](ai/ai_player_init.py) — инициализация
    - [`ai_player_state.py`](ai/ai_player_state.py) — управление состоянием
    - [`ai_player_reset.py`](ai/ai_player_reset.py) — сброс состояния
    - [`ai_player_movement.py`](ai/ai_player_movement.py) — движение
    - [`ai_player_movement_helpers.py`](ai/ai_player_movement_helpers.py) — вспомогательные методы движения
    - [`ai_player_utils.py`](ai/ai_player_utils.py) — утилиты
    - [`ai_player_cache.py`](ai/ai_player_cache.py) — кэширование
    - [`ai_player_debug_visualization.py`](ai/ai_player_debug_visualization.py) — визуализация отладки
    - [`ai_player_loop_prevention.py`](ai/ai_player_loop_prevention.py) — предотвращение зацикливания
    - [`ai_player_models.py`](ai/ai_player_models.py) — модели данных
    - [`ai_player_fallback.py`](ai/ai_player_fallback.py) — fallback логика
    - [`ai_player_protocol.py`](ai/ai_player_protocol.py) — протокол AIPlayer
  - **Новые аналитические модули:**
    - [`analysis/analyze_performance_degradation.py`](ai/analysis/analyze_performance_degradation.py) — анализ деградации
    - [`analysis/analyze_winrate_degradation.py`](ai/analysis/analyze_winrate_degradation.py) — анализ винрейта
    - [`analysis/analyze_ball_loss.py`](ai/analysis/analyze_ball_loss.py) — анализ потерь мяча
    - [`exceptions.py`](ai/exceptions.py) — кастомные исключения
    - [`config.py`](ai/config.py) — конфигурация зон и параметров
    - [`game_state.py`](ai/game_state.py) — состояние игры
  - **Улучшения физики и игрового движка:**
    - [`game/physics/`](game/physics/) — модули физики
    - [`physics/brick_collisions.py`](game/physics/brick_collisions.py) — столкновения с кирпичами
    - [`physics/game_state_loss.py`](game/physics/game_state_loss.py) — состояние потери
    - [`physics/game_state_restart.py`](game/physics/game_state_restart.py) — рестарт
    - [`physics/game_state_victory.py`](game/physics/game_state_victory.py) — победа
    - [`game/physics/__init__.py`](game/physics/__init__.py) — фасад физики
  - **Расширенная документация:**
    - [`docs/docs/TRAJECTORY_CLUSTERING_AND_METRICS.md`](.docs/docs/TRAJECTORY_CLUSTERING_AND_METRICS.md) — кластеризация траекторий
    - [`docs/docs/REACTION_TIME_METRICS_IMPLEMENTATION.md`](.docs/docs/REACTION_TIME_METRICS_IMPLEMENTATION.md) — метрики времени реакции
    - [`docs/docs/AI_ARCHITECTURE_DIAGRAM.md`](.docs/docs/AI_ARCHITECTURE_DIAGRAM.md) — диаграмма архитектуры
- **Обновление структуры проекта** — подтверждено соответствие актуальной структуре:
  - Все файлы AI системы реорганизованы в пакеты по функциональности
  - Используется паттерн Mixin для расширения функциональности AIPlayer
  - Высокая связность и низкое зацепление модулей

### v1.6.0 (2026-03-11)

- **Консолидация логгеров/метрик** — созданы центральные модули:
  - [`utils/logging.py`](utils/logging.py) — единый модуль с AsyncLogger, BufferedLogger, PerformanceLogger, ReactionTimeTracker, ReactionMetrics, PerformanceAnalyzer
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
- **Оптимизация позиционирования** — обновлены алгоритмы позиционирования в [`ai_player_position_optimization_part1.py`](ai/ai_player_position_optimization_part1.py)
- **Предотвращение зацикливания** — улучшена система предотвращения зацикливания в [`ai_player_loop_prevention.py`](ai/ai_player_loop_prevention.py)
- **Система зон** — добавлена система зон для продвинутого позиционирования в [`ai_player_zones.py`](ai/ai_player_zones.py)
- **Движение** — обновлена логика движения в [`ai_player_movement_core_part2.py`](ai/ai_player_movement_core_part2.py)

### v1.4.0 (ранее)

- Интеграция mypy и pyright для статического анализа
- Оптимизация зависимостей в скриптах запуска
- Очистка неиспользуемых импортов

## 🎮 Управление

- Игра запускается в авторежиме AI по умолчанию
- Для ручного управления используйте клавиши курсора
- ESC для выхода
