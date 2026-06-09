# План исправления проблем статического анализа

## Приоритеты: P0 (критические) → P1 (высокие) → P2 (средние) → P3 (низкие)

---

## Фаза 1: P0 — Блокирующие ошибки (2 шт.)

### 1.1. BROKEN_IMPORT: `utils/analyze_ball_loss.py:220`

**Проблема:** `Tuple` используется в аннотации возврата функции `_detect_target_mismatch_issues`, но не импортирован из `typing`. При определении функции возникнет `NameError`.

**Исправление:**
- Добавить `Tuple` в импорт на строке 8: `from typing import Any, Dict, List, Tuple`
- Убрать `cast` (не используется): `from typing import Any, Dict, List, Tuple, cast`

**Файл:** `utils/analyze_ball_loss.py`
**Трудозатраты:** 1 мин

---

### 1.2. BROKEN_IMPORT: `game/game_loop_init_helpers.py:13-17`

**Проблема:** В блоке `except ImportError` после падения `from .game_config import SCREEN_HEIGHT, SCREEN_WIDTH` переменные `SCREEN_HEIGHT` и `SCREEN_WIDTH` остаются неопределёнными, что приведёт к `NameError` в `render_loading_message()`.

**Исправление:**
- В блоке `except` добавить fallback-значения для `SCREEN_HEIGHT` и `SCREEN_WIDTH`:
```python
except ImportError:
    from game.game_utils import resource_path
    SCREEN_HEIGHT = 600   # или получить из pygame.display.Info()
    SCREEN_WIDTH = 800
```

**Файл:** `game/game_loop_init_helpers.py`
**Трудозатраты:** 3 мин

---

## Фаза 2: P1 — Недостижимый код и логика (6 шт.)

### 2.1. DEAD_CODE: `ai/ai_player_state.py:92,169-195`

**Проблема:** `_should_skip_calculation()` всегда возвращает `False`. Весь блок адаптивного пропуска вычислений на строке 92 недостижим. `_should_skip_heavy_calculations()` никогда не вернёт `True` из-за отсутствия инкремента `_trajectory_stability_counter`.

**Варианты решения:**
- **Вариант A (рекомендуемый):** Удалить мёртвый код — методы `_should_skip_heavy_calculations()`, `_should_skip_calculation()` и условие на стр. 92-100. Оставить только строки 102+.
- **Вариант B:** Реализовать инкремент `_trajectory_stability_counter` и доработать логику `_should_skip_calculation()`.

**Выбор:** Вариант A, так как в документации сказано "ПРОПУСК ОТКЛЮЧЁН" и отключение осознанное.

**Файл:** `ai/ai_player_state.py`
**Трудозатраты:** 5 мин

---

### 2.2. DEAD_CODE: `ai/reaction_time_metrics.py:120-128`

**Проблема:** `elif in_separation_zone and not integrate_with_game_state._last_in_zone` — условие **идентично** `if` на строке 72. Блок на строках 120-128 никогда не выполнится.

**Исправление:** Удалить блок `elif` (строки 120-135), так как идентичное условие уже обработано выше.

**Файл:** `ai/reaction_time_metrics.py`
**Трудозатраты:** 3 мин

---

### 2.3. DEAD_CODE: `ai/ai_player_main_loop.py:216-218`

**Проблема:** `get_adjusted_paddle_speed` в `AIPlayerMainLoopMixin` переопределён, но MRO класса `AIPlayer` ставит `AIPlayerMatchProcessingMixin.get_adjusted_paddle_speed` (из `ai_player_match_processing.py:160`) выше по приоритету. Реализация в `AIPlayerMainLoopMixin` никогда не вызывается.

**Исправление:** Удалить метод `get_adjusted_paddle_speed` из `AIPlayerMainLoopMixin` (файл `ai_player_main_loop.py`, строки 216-218). Он дублируется в `AIPlayerMatchProcessingMixin`.

**Файл:** `ai/ai_player_main_loop.py`
**Трудозатраты:** 2 мин

---

### 2.4. DEAD_CODE: `ai/trajectory/trajectory_prediction.py:268-276`

**Проблема:** Метод `visualize_trajectory` — тело состоит из `if len < 2: return` и пустого конца. Нет кода отрисовки.

**Исправление:** Удалить пустой метод `visualize_trajectory`.

**Файл:** `ai/trajectory/trajectory_prediction.py`
**Трудозатраты:** 1 мин

---

### 2.5. DEAD_CODE: `ai/learning/learning_ml_model.py:66-86`

**Проблема:** Первое определение `predict_success_probability` (строка 66) немедленно переопределяется вторым на строке 88.

**Исправление:** Удалить первое определение (строки 66-86), оставив только второе.

**Файл:** `ai/learning/learning_ml_model.py`
**Трудозатраты:** 2 мин

---

### 2.6. DEAD_CODE: тестовые фикстуры

**Проблема:** В `tests/ai/trajectory/test_trajectory_bounce.py` строки 155-157 и 202-209 — код после `return gs`, который никогда не выполняется.

**Исправление:** Удалить недостижимые строки в обеих фикстурах `mock_game_state`.

**Файл:** `tests/ai/trajectory/test_trajectory_bounce.py`
**Трудозатраты:** 3 мин

---

## Фаза 3: P2 — Массовая чистка импортов (58 шт.)

### 3.1. `game/game_loop_physics_restart_collision.py`

**Проблема:** 12 неиспользуемых импортов — `math`, `random`, `threading`, `game_state`, `BALL_SIZE`, `BALL_SPEED_DEFAULT`, `BALL_SPEED_MAX`, `BALL_SPEED_MIN`, `BALL_SPEED_REDUCTION_ON_LOSS`, `RANDOM_BALL_START_DIRECTION`, `build_bricks`.

**Исправление:** Удалить все неиспользуемые импорты. Оставить: `from .game_loop_physics_restart_training import handle_game_restart_training`, `import sys`, `import time`, `from typing import Any, Optional, Tuple`, `from ai.ai_player import AIPlayer`, `from .game_config import BRICK_COLS, BRICK_ROWS, MAX_LIVES`, `from .game_models import Ball, Paddle`.

**Трудозатраты:** 3 мин

---

### 3.2. `game/game_loop_physics_restart_victory.py`

**Проблема:** 16 неиспользуемых импортов.

**Исправление:** Удалить `math`, `random`, `sys`, `threading`, `time`, `game_state`, `BALL_SIZE`, `BALL_SPEED_DEFAULT`, `BALL_SPEED_MAX`, `BALL_SPEED_MIN`, `BALL_SPEED_REDUCTION_ON_LOSS`, `BRICK_COLS`, `BRICK_ROWS`, `MAX_LIVES`, `RANDOM_BALL_START_DIRECTION`, `build_bricks`. Оставить: `from .game_loop_physics_restart_training import handle_game_restart_training`, `from typing import Any, Optional, Tuple`, `from ai.ai_player import AIPlayer`, `from .game_models import Ball, Paddle`.

**Трудозатраты:** 3 мин

---

### 3.3. `game/game_loop_physics_restart_training.py`

**Проблема:** Неиспользуемые импорты `BALL_SIZE`, `BALL_SPEED_REDUCTION_ON_LOSS`.

**Исправление:** Удалить указанные импорты из `from .game_config import ...`.

**Трудозатраты:** 1 мин

---

### 3.4. Импорты в `ai/` (10 шт.)

| Файл | Что удалить |
|---|---|
| `ai/ai_player_cache.py:7` | `Dict`, `Any` из `typing` |
| `ai/ai_player_match_processing.py:7` | `import logging` |
| `ai/loop_tracking.py:5` | `Any` из `typing` |
| `ai/reaction_time_metrics.py:24` | `import time` |
| `ai/reaction_time_metrics.py:30` | `create_reaction_time_tracker` |
| `ai/trajectory/trajectory_prediction.py:13` | `Tuple` из `typing` |
| `ai/trajectory/trajectory_prediction.py:303` | Убрать теневой локальный импорт (уже есть модульный) |
| `ai/strategy/paddle_target_setter_helpers.py:7-14` | 4 неиспользуемых импорта из `.paddle_constants` |
| `ai/strategy/paddle_constants.py:3` | `Dict`, `Optional` из `typing` |
| `ai/utils/loggers_performance.py:12` | `_extract_bundled_ai_files` |
| `ai/positioning/position_calculations.py:7-8` | `import math`, `Optional` из `typing` |
| `ai/positioning/ceiling_bounce_handler.py:7` | `import math` |
| `ai/metrics/metric_b.py:10` | `Optional` из `typing` |

**Трудозатраты:** 10 мин

---

### 3.5. Импорты в `tests/` и `utils/` (18 шт.)

| Файл | Что удалить |
|---|---|
| `utils/__init__.py:7` | `import json` |
| `tests/game/conftest.py:6` | `import os` |
| `tests/game/test_game_settings_overrides.py:1` | `import os` |
| `tests/game/config/test_level_settings.py:5-6` | `import json`, `import tempfile` |
| `tests/ai/*/test_*.py` (14 файлов) | Неиспользуемые импорты из `typing` и `unittest.mock` |

**Трудозатраты:** 15 мин

---

## Фаза 4: P2 — Неиспользуемые переменные (17 шт.)

### 4.1. Переменные в `game/`

| Файл | Строка | Переменная | Действие |
|---|---|---|---|
| `game/game_loop_init_core.py` | 82 | `pygame_init_time` | Удалить присваивание |
| `game/level_generator.py` | 341 | `_default_generator` | Удалить определение |

### 4.2. Переменные в `ai/`

| Файл | Строка | Действие |
|---|---|---|
| `ai/ai_player_debug_visualization.py:19` | Удалить импорт `gs_container` |
| `ai/ai_player_debug_visualization.py:69` | Удалить `learning_progress` |
| `ai/async_trajectory_predictor.py:39` | Удалить `self._loop` |
| `ai/trajectory/trajectory_evaluation.py:91,93` | Удалить параметры `paddle_width`, `bricks_count` из `_bounce_angle_for_position` |
| `ai/trajectory/trajectory_simulation.py:28,39` | Использовать параметры вместо хардкода `max_points=500` |
| `ai/strategy/paddle_fixed_target_handler.py:180-185` | Удалить мёртвые вычисления |
| `ai/strategy/ai_player_movement_core_part1.py:50-83` | Удалить неиспользуемые параметры |
| `ai/targeting/target_calculation.py:73-77` | Удалить `_strategy_weights` |
| `ai/targeting/position_calculator.py:195` | Удалить `paddle_center` |
| `ai/metrics/reaction_metrics_tracker.py:41,48,51-53` | Удалить 5 неиспользуемых полей |
| `ai/learning/learning_ml_model.py:95-97` | Удалить `features_count` |
| `ai/learning/learning_interface.py:175` | Удалить `time_pressure` |

### 4.3. Переменная в `ai/ai_player_reset.py`

**Проблема:** Строки 22-35 — `performance_metrics` переинициализируется в `AIPlayerResetMixin.__init__`, но затем немедленно перезаписывается `_load_and_reset_metrics()` в главной цепочке инициализации.

**Исправление:** Удалить дублирующую инициализацию `performance_metrics` из `AIPlayerResetMixin.__init__`.

**Трудозатраты на п.4:** 15 мин

---

## Фаза 5: P3 — Неиспользуемые константы (31 шт.)

### 5.1. `ai/loop_prevention_constants.py` — 19 неиспользуемых констант

**Проблема:** 19 из 29 констант файла никогда не импортируются нигде в проекте.

**Исправление:** 
- Вариант A: Удалить все неиспользуемые константы
- Вариант B (рекомендуемый): Проверить, какие константы импортируются в `loop_detectors_*.py` и `loop_handlers_*.py`, и удалить только действительно неиспользуемые
- Вариант C: Оставить как документацию (все константы потенциально полезны)

**Для реализации:** Потребуется grep по проекту для точного определения используемых констант.

**Трудозатраты:** 5 мин + время на проверку

### 5.2. `ai/trajectory/trajectory_prediction.py` — 9 неиспользуемых констант

**Проблема:** Константы определены, но их значения захардкожены в функциях.

**Исправление:** Заменить хардкод на использование констант ИЛИ удалить константы. Рекомендуется заменить хардкод на константы (улучшает поддерживаемость).

**Трудозатраты:** 10 мин

### 5.3. `ai/trajectory/ball_simulation.py:20` и `ai/targeting/offset_calculations.py:25`

**Исправление:** Удалить `PADDLE_ANGLE_RIGHT_EDGE` (1 шт.) и `VELOCITY_THRESHOLD` (1 шт.), так как не используются.

**Трудозатраты:** 1 мин

---

## Фаза 6: P3 — Неиспользуемые выражения (2 шт.)

### 6.1. `ai/strategy/paddle_target.py:280`

**Проблема:** `self.target_tracker.get_target_source()` — возврат игнорируется.

**Исправление:** Удалить строку или использовать результат (присвоить переменной или проверить).

### 6.2. `ai/targeting/target_selector.py:400-402`

**Проблема:** `game_state.ball_position.y if game_state else 0` — результат вычислен и выброшен.

**Исправление:** Удалить бесполезное выражение.

**Трудозатраты:** 2 мин

---

## Фаза 7: P3 — Мёртвые заглушки (2 шт.)

### 7.1. `ai/strategy/paddle_movement.py:23-24`

**Проблема:** `class PositionOptimizer: pass` — заглушка, никогда не используется.

**Исправление:** Удалить класс.

### 7.2. `ai/strategy/paddle_fixed.py:206-208`

**Проблема:** `_check_brick_bounce_immediate_and_reset` — всегда возвращает `False`, параметр `ball_y` не используется.

**Исправление:** Удалить метод. Убрать вызов на строке 78.

**Трудозатраты:** 3 мин

---

## Фаза 8: Проверка и верификация

### 8.1. Запуск тестов
- `pytest tests/` — убедиться, что все тесты проходят
- Особое внимание: тесты, связанные с изменёнными файлами

### 8.2. Линтеры
- `flake8 --max-line-length=79 ai/ game/ tests/ utils/`
- `pylint --max-line-length=79 ai/ game/ tests/ utils/`

### 8.3. Ручная проверка
- Проверить, что `ai_player_state.py` корректно обрабатывает update_game_state без пропуска кадров
- Проверить, что `game_loop_init_helpers.py` корректно работает при падении импорта

**Трудозатраты:** 20 мин

---

## Сводка трудозатрат

| Фаза | Описание | Время |
|---|---|---|
| 1 | P0 — Блокирующие ошибки | 4 мин |
| 2 | P1 — Мёртвый код и логика | 16 мин |
| 3 | P2 — Чистка импортов | 32 мин |
| 4 | P2 — Неиспользуемые переменные | 15 мин |
| 5 | P3 — Неиспользуемые константы | 16 мин |
| 6 | P3 — Неиспользуемые выражения | 2 мин |
| 7 | P3 — Заглушки | 3 мин |
| 8 | Проверка и тесты | 20 мин |
| **Итого** | | **~108 мин (1.8 часа)** |

## Зависимости

- Фаза 1 → независима, можно начинать с неё
- Фаза 2 → независима
- Фаза 3-7 → независимы друг от друга, можно выполнять параллельно
- Фаза 8 → только после всех остальных фаз
