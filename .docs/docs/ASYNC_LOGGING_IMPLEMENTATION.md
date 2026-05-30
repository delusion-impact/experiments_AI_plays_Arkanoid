# Реализация асинхронного логирования

---

## РЕАЛИЗОВАНО: Асинхронное логирование в отдельном потоке

### Проблема:
- Логирование было синхронным и блокировало основной поток игры
- Ротация файлов логов вызывала фризы на ~1 секунду
- При высокой частоте логирования это создавало заметные задержки

### Решение:
- Реализовано асинхронное логирование с использованием `QueueHandler` и `QueueListener`
- Логи записываются в очередь и обрабатываются в отдельном потоке
- Основной поток игры не блокируется при записи логов

---

## АРХИТЕКТУРА

### Основной модуль: `ai/utils/loggers.py`

Содержит два основных класса:

1. **`AsyncLogger`** — базовая обёртка для асинхронного логирования
2. **`PerformanceLogger`** — наследник AsyncLogger с метриками производительности

Старые файлы (`ai/async_logging_handler.py`, `ai/buffered_logger.py`, `ai/performance_logger.py`) — **устаревшие фасады**, которые реэкспортируют классы из `ai/utils/loggers.py`.

### Новая структура `ai/performance/`:

- `ai/performance/logging_core.py` — PerformanceLogger (другая реализация)
- `ai/performance/logging_analytics.py` — PerformanceAnalytics

---

## КАК ЭТО РАБОТАЕТ

### До (синхронное логирование):
```
Основной поток: logger.debug() → FileHandler.emit() → запись в файл (блокирует)
```

### После (асинхронное логирование):
```
Основной поток: logger.debug() → QueueHandler.emit() → добавление в очередь (не блокирует)
Отдельный поток: QueueListener → извлечение из очереди → FileHandler.emit() → запись в файл
```

### Класс AsyncLogger (`ai/utils/loggers.py`):

```python
class AsyncLogger:
    def __init__(self):
        self.log_queue = None          # queue.Queue(-1) — неограниченная очередь
        self.queue_handler = None      # QueueHandler
        self.queue_listener = None     # QueueListener
        self._is_setup = False

    def setup_async_logging(self, file_handler, log_level, logger=None) -> Logger:
        # Создаёт QueueHandler + QueueListener
        # Запускает listener в отдельном потоке
        # Добавляет QueueHandler к логгеру

    def stop(self):
        # Останавливает listener
        # Очищает очередь
```

### Класс PerformanceLogger (`ai/utils/loggers.py`):

Наследует AsyncLogger, добавляет:
- `session_id` — уникальный ID сессии
- `actions_log` — буфер действий (макс. 1000 записей)
- `game_results` — результаты игр
- Автосохранение каждые 100 действий
- Очистка старых session-логов при старте (оставляет только последний)

Методы:
- `log_action(action_data)` — запись действия
- `log_game_start(game_state)` — начало игры
- `log_game_end(game_state, success, final_score)` — конец игры
- `log_paddle_movement(from_x, to_x, reason, confidence)` — движение платформы
- `log_ball_paddle_positions(...)` — позиции мяча и платформы
- `log_trajectory_prediction(predicted, actual)` — предсказание траектории
- `log_decision_making(reason, options, chosen, confidence)` — принятие решений
- `log_performance_metrics(metrics)` — метрики производительности
- `save_session_log()` — сохранение лога сессии
- `save_game_result(game_result)` — сохранение результата игры

---

## ПРЕИМУЩЕСТВА

1. **Не блокирует основной поток:**
   - Запись в очередь происходит мгновенно
   - Основной поток игры не останавливается

2. **Ротация файлов не вызывает фризов:**
   - Ротация происходит в отдельном потоке
   - Игровой цикл продолжает работать

3. **Высокая производительность:**
   - Очередь обрабатывается асинхронно
   - Множественные логи не блокируют игру

4. **Защита от утечки памяти:**
   - Буфер ограничен 1000 записей
   - При превышении — обрезка до 500

---

## ТЕХНИЧЕСКИЕ ДЕТАЛИ

### QueueHandler:
- Отправляет логи в очередь
- Не блокирует основной поток
- Работает мгновенно

### QueueListener:
- Обрабатывает логи в отдельном потоке
- Использует `file_handler` для записи в файл
- Автоматически запускается при вызове `start()`

### Очередь:
- Неограниченная очередь (`queue.Queue(-1)`)
- Потокобезопасная
- Автоматически обрабатывается `QueueListener`

### Кастомный JSON Encoder:
- Сериализация Point → `{"x": ..., "y": ...}`
- Сериализация pygame.Rect → `{"x": ..., "y": ..., "width": ..., ...}`

---

## ВАЖНЫЕ ЗАМЕЧАНИЯ

1. **Остановка логирования:**
   - При завершении программы нужно вызвать `stop_async_logging()`
   - Это гарантирует, что все логи будут записаны

2. **Единый экземпляр:**
   - Используется глобальный экземпляр `AsyncLogger`
   - Все логгеры используют одну очередь и один listener

3. **Совместимость:**
   - Работает с любыми `Handler` (включая `RotatingLinesFileHandler`)
   - Не требует изменений в коде, который использует логирование

4. **Где искать реализацию:**
   - **Основная:** `ai/utils/loggers.py` (консолидированный модуль, ~600 строк)
   - **Устаревшие фасады:** `ai/async_logging_handler.py`, `ai/buffered_logger.py`, `ai/performance_logger.py`
   - **Альтернативная:** `ai/performance/logging_core.py` + `ai/performance/logging_analytics.py`
   - **Общий логгер:** `utils/logging.py`

---

## ГОТОВНОСТЬ К ТЕСТИРОВАНИЮ

Асинхронное логирование готово к использованию. Ожидается:
- Устранение фризов из-за логирования
- Плавная работа игры даже при высокой частоте логирования
- Стабильность при ротации файлов логов
