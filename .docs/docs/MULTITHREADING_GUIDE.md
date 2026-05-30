# Руководство по запуску игры в многопоточном режиме

## Обзор

Многопоточный режим использует `AsyncTrajectoryPredictor` для выполнения расчётов траектории в отдельных потоках (`ThreadPoolExecutor`), что позволяет не блокировать основной игровой цикл.

**Многопоточность включена по умолчанию** через `create_ai_player()` в `game/game_utils.py`.

---

## Быстрый старт

### Использовать `create_ai_player()` (рекомендуется)

```python
from game.game_utils import create_ai_player

ai_player = create_ai_player(SCREEN_WIDTH, SCREEN_HEIGHT, debug_mode=True)
# Многопоточность включается автоматически через переменные окружения
```

### Создать AIPlayer напрямую

```python
from ai.ai_player import AIPlayer

ai_player = AIPlayer(
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    debug_mode=True,
    use_async_trajectory=True,      # Включить асинхронные расчёты
    async_max_workers=2              # Количество потоков (рекомендуется 2)
)
```

---

## Настройка через переменные окружения

```python
import os

USE_ASYNC_TRAJECTORY = os.getenv("AI_USE_ASYNC_TRAJECTORY", "true").lower() == "true"
ASYNC_MAX_WORKERS = int(os.getenv("AI_ASYNC_MAX_WORKERS", "2"))
```

Значение по умолчанию в `game/game_utils.py`:
```python
USE_ASYNC_TRAJECTORY = os.getenv("AI_USE_ASYNC_TRAJECTORY", "true").lower() == "true"
ASYNC_MAX_WORKERS = int(os.getenv("AI_ASYNC_MAX_WORKERS", "2"))
```

### Запуск с переменными окружения:
```bash
# Windows PowerShell
$env:AI_USE_ASYNC_TRAJECTORY="true"; $env:AI_ASYNC_MAX_WORKERS="4"; python game/PyGameBall.py

# Windows CMD
set AI_USE_ASYNC_TRAJECTORY=true && set AI_ASYNC_MAX_WORKERS=4 && python game/PyGameBall.py

# Linux/Mac
AI_USE_ASYNC_TRAJECTORY=true AI_ASYNC_MAX_WORKERS=4 python game/PyGameBall.py
```

---

## Как это работает

### AsyncTrajectoryPredictor (`ai/async_trajectory_predictor.py`)

Оборачивает `TrajectoryPredictor` и выполняет методы в `ThreadPoolExecutor`:

```python
class AsyncTrajectoryPredictor:
    def __init__(self, screen_width, screen_height, max_workers=2):
        self.predictor = TrajectoryPredictor(screen_width, screen_height)
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
```

**Асинхронные методы** (возвращают `Future`):
- `predict_trajectory_async(game_state, max_points)`
- `predict_paddle_intersection_async(game_state, paddle_y)`
- `predict_after_bounce_trajectory_async(game_state, bounce_point, bounce_x)`
- `get_optimized_trajectory_async(game_state, max_relevant_points)`
- `get_adaptive_trajectory_async(game_state, ball_y, paddle_y)`

**Синхронные fallback-методы** (выполняются в текущем потоке):
- `predict_trajectory_sync(game_state, max_points)`
- `predict_paddle_intersection_sync(game_state, paddle_y)`
- и т.д.

**Проксирование:** `__getattr__` проксирует нереализованные методы к внутреннему `TrajectoryPredictor`.

---

### Синхронный режим
- Расчёты выполняются в основном потоке
- Блокирует игровой цикл во время расчётов
- Используется когда `use_async_trajectory=False`

### Асинхронный режим (многопоточный) — по умолчанию
- Расчёты выполняются в отдельных потоках через `ThreadPoolExecutor`
- Не блокирует основной игровой цикл
- Использует синхронные методы-обёртки для обратной совместимости

---

## Рекомендации

### Количество потоков (async_max_workers)

- **1 поток**: Минимальная нагрузка, без параллелизма
- **2 потока** (по умолчанию): Оптимальный баланс для большинства случаев
- **3-4 потока**: Для мощных систем
- **>4 потока**: Обычно избыточно, может снизить производительность

### Когда использовать

✅ **Используйте асинхронный режим, если:**
- Замечаете задержки в игре при расчётах траектории
- Играете на многоядерном процессоре
- Нужна максимальная производительность

❌ **Отключите, если:**
- Игра работает плавно без задержек
- На слабом одноядерном процессоре
- Возникают проблемы с синхронизацией

---

## Проверка работы

После включения многопоточного режима проверьте:

1. **Логи**: В логах должно быть видно использование `AsyncTrajectoryPredictor`
2. **Производительность**: Игра должна работать плавнее, без задержек
3. **CPU**: В диспетчере задач должно быть видно использование нескольких ядер

---

## Отладка

Если возникают проблемы:

1. **Проверьте логи**: Ищите ошибки, связанные с `AsyncTrajectoryPredictor`
2. **Уменьшите количество потоков**: Попробуйте `async_max_workers=1`
3. **Отключите асинхронный режим**: `AI_USE_ASYNC_TRAJECTORY=false` или `use_async_trajectory=False`
4. **Проверьте совместимость**: Убедитесь, что все методы вызываются корректно

---

## Пример полной интеграции

```python
import os
from game.game_utils import create_ai_player

# Настройки многопоточности (автоматически из переменных окружения)
USE_ASYNC_TRAJECTORY = os.getenv("AI_USE_ASYNC_TRAJECTORY", "true").lower() == "true"
ASYNC_MAX_WORKERS = int(os.getenv("AI_ASYNC_MAX_WORKERS", "2"))

ai_player = create_ai_player(SCREEN_WIDTH, SCREEN_HEIGHT, debug_mode=True)
print(f"Многопоточность: {'включена' if USE_ASYNC_TRAJECTORY else 'выключена'}")
print(f"Потоков: {ASYNC_MAX_WORKERS}")
```

---

## Дополнительная информация

- `AsyncTrajectoryPredictor` автоматически использует синхронные методы для обратной совместимости
- Все существующие вызовы работают без изменений (через `__getattr__`)
- Кэширование работает так же, как в синхронном режиме
- При завершении игры executor автоматически завершается через `shutdown()`
- `ai/async_trajectory_example.py` — пример использования
