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
  - `ai_player.py` — главный класс AI-игрока
  - `ai_player_ball_tracking.py` — отслеживание мяча
  - `ai_player_movement.py` — управление движением ракетки
  - `ai_player_positioning.py` — позиционирование игрока
  - `ai_player_targeting.py` — выбор цели
  - `ai_player_state.py` — управление состоянием

- **Предсказание траекторий:**
  - `ai/trajectory/` — модули предсказания траекторий
    - `trajectory_prediction.py` — основной класс TrajectoryPredictor
  - `async_trajectory_predictor.py` — асинхронное предсказание

- **Система обучения:**
  - `ai/learning/` — пакет системы машинного обучения
    - `learning_core.py` — основной класс LearningSystem
    - `learning_analysis.py` — анализ траекторий
    - `learning_interface.py` — интерфейс пользователя
  - `lazy_learning_system.py` — ленивое обучение
  - `ai_player_learning.py` — интеграция обучения
  - `ai_player_models.py` — модели ML

- **Оптимизация и производительность:**
  - `ai/performance/` — пакет логирования и аналитики
    - `logging_core.py` — основное логирование
    - `logging_analytics.py` — аналитика
  - `performance_logger.py` — логирование производительности (фасад)
  - `performance_monitor.py` — мониторинг производительности
  - `ai_player_cache.py` — кэширование
  - `position_optimizer.py` — оптимизация позиции

- **Предотвращение зацикливания:**
  - `ai_player_loop_prevention.py` — обнаружение и предотвращение циклов

- **Аналитика:**
  - `reaction_time_metrics.py` — метрики времени реакции
  - `game_state.py` — состояние игры
  - `ai_player_metrics.py` — сбор метрик

- **Стратегии:**
  - `ai/strategy/` — модули стратегий игры
  - `ai/targeting/` — модули выбора цели

- **Анализ:**
  - `ai/analysis/` — инструменты анализа игры
  - `ai/models/` — обученные модели

### Игровой движок (`game/`)

- `PyGameBall.py` — главный файл игры
- `game_loop_physics.py` — фасад модуля физики/столкновений
- `game_loop_physics_ball.py` — обновление мяча и базовая физика
- `game_loop_physics_paddle.py` — столкновения и взаимодействие с платформой
- `game_loop_physics_bricks.py` — столкновения с кирпичами
- `game_loop_physics_loss.py` — потеря мяча и позиционирование на платформе
- `game_loop_physics_restart.py` — рестарт игры, жизни и победа
- `game_loop_ai.py` — AI интеграция в игровой цикл
- `game_loop_events.py` — обработка событий
- `game_loop_initialization.py` — инициализация
- `game_loop_rendering.py` — отрисовка
- `settings.py` — настройки игры
- `game_config.py` — конфигурация
- `game_models.py` — игровые модели
- `level_generator.py` — генерация уровней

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

![Block Cloud](resources/blockcloud.png)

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

- [Структура проекта](docs/docs/PROJECT_STRUCTURE.md)
- [Архитектура AI](docs/docs/AI_ARCHITECTURE.md)
- [Многопоточность](docs/docs/MULTITHREADING_GUIDE.md)
- [Руководство по сбросу обучения](docs/docs/RESET_LEARNING_GUIDE.md)

## 🔧 Конфигурация

Основные настройки в `game/settings.py`:
- Размеры экрана и ракетки
- Скорость мяча
- Параметры AI
- Настройки обучения

## 📊 Возможности AI

![AI HAS NO Capabilities](resources/5000.png)
![AI HAS NO Capabilities](resources/no_error.png)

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

## 🛠️ Последние изменения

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
