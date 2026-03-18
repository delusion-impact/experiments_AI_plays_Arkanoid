# Система метрик времени реакции для Arkanoid

Документация по имплементации системы отслеживания времени реакции игрока/AI в игре Arkanoid.

## Оглавление

1. [Концепция](#концепция)
2. [Основные метрики](#основные-метрики)
3. [Зона разделения (Separation Zone)](#зона-разделения-separation-zone)
4. [Полный код](#полный-код)
5. [Как интегрировать](#как-интегрировать)
6. [Интерпретация результатов](#интерпретация-результатов)

---

## Концепция

Система измеряет время реакции игрока/AI от момента, когда мяч входит в определённую зону (зона разделения), до момента начала движения платформы к целевой позиции.

```
Время реакции = Время начала движения платформы - Время входа мяча в зону разделения
```

### Почему это работает для AI и человека

- **AI**: Мгновенно предсказывает траекторию и начинает движение. Время реакции ~0-5 мс.
- **Человек**: Ему нужно увидеть мяч, обработать информацию и начать движение. Среднее время реакции ~150-400 мс.

---

## Основные метрики

| Метрика | Описание |
|---------|----------|
| **Reaction Time** | Время от входа мяча в зону до начала движения платформы (мс) |
| **Time to Intercept** | Время, доступное платформе для достижения точки перехвата |
| **Intercept Success Rate** | Процент успешных перехватов (0-100%) |
| **Reaction Score** | Комплексная оценка (0-100) |
| **Performance Grade** | Оценка: Отлично/Хорошо/Удовлетворительно/Плохо |

### Эталонные значения времени реакции человека

```python
HUMAN_REACTION_TIME_MIN_MS = 150   # Спортсмен
HUMAN_REACTION_TIME_AVG_MS = 250   # Средний человек
HUMAN_REACTION_TIME_MAX_MS = 400   # Медленный человек
```

---

## Зона разделения (Separation Zone)

Зона разделения - это область на экране, где мяч движется к платформе и у игрока/AI есть время среагировать.

```
┌─────────────────────────────────────────────────────────┐
│                                                         │
│  ←────── Зона разделения (y: 226-540) ──────→           │
│                                                         │
│     ● (мяч входит в зону)                              │
│       ↓                                                │
│       ↓                                                │
│       ↓                                                │
│     ═══════ (платформа)                                 │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

**Параметры:**
- `SEPARATION_ZONE_TOP` = 226 (верхняя граница)
- `SEPARATION_ZONE_BOTTOM` = 540 (положение платформы)

**Условие входа в зону:**
```python
in_separation_zone = (
    separation_zone_top <= ball_y <= separation_zone_bottom 
    and ball_vel_y > 0  # мяч движется ВНИЗ к платформе
)
```

---

## Полный код

Ниже представлен полный, готовый к использованию код. Скопируйте его в отдельный файл (например, `reaction_tracker.py`).

### reaction_tracker.py

```python
"""
Модуль отслеживания времени реакции для Arkanoid.

Может использоваться как для AI, так и для человека-игрока.
"""

import time
import statistics
from dataclasses import dataclass, field
from typing import List, Optional


# ============================================================================
# Константы - эталонное время реакции человека
# ============================================================================

HUMAN_REACTION_TIME_MIN_MS = 150    # Спортсмен
HUMAN_REACTION_TIME_AVG_MS = 250   # Средний человек  
HUMAN_REACTION_TIME_MAX_MS = 400    # Медленный человек
DEFAULT_FPS = 60


# ============================================================================
# Dataclasses для хранения данных
# ============================================================================

@dataclass
class ReactionEvent:
    """Одно событие реакции."""
    ball_entered_zone_time: float = 0.0      # Время входа мяча в зону (секунды)
    paddle_movement_start_time: float = 0.0  # Время начала движения (секунды)
    reaction_time_ms: float = 0.0            # Время реакции (мс)
    ball_speed: int = 0                      # Скорость мяча
    ball_position: tuple = (0, 0)            # Позиция мяча при входе в зону
    distance_to_target: float = 0.0           # Расстояние до целевой позиции
    time_to_intercept: float = 0.0            # Время до перехвата
    successful_intercept: bool = False        # Успешный перехват?
    frame_number: int = 0                     # Номер кадра


@dataclass
class ReactionMetrics:
    """Агрегированные метрики за игру."""
    total_events: int = 0
    events: List[ReactionEvent] = field(default_factory=list)
    avg_reaction_time_ms: float = 0.0
    min_reaction_time_ms: float = float('inf')
    max_reaction_time_ms: float = 0.0
    std_reaction_time_ms: float = 0.0
    avg_ball_speed: float = 0.0
    intercept_success_rate: float = 0.0
    avg_time_to_intercept: float = 0.0
    reaction_score: float = 0.0
    relative_performance: float = 0.0
    performance_grade: str = "N/A"


# ============================================================================
# Класс трекера времени реакции
# ============================================================================

class ReactionTimeTracker:
    """
    Трекер времени реакции платформы.
    
    Использование:
        tracker = ReactionTimeTracker(fps=60)
        
        # В игровом цикле:
        tracker.on_ball_enter_separation_zone(ball_speed, ball_position, frame_number)
        tracker.on_paddle_movement_start(paddle_x, ball_speed, current_frame)
        
        # После игры:
        metrics = tracker.calculate_metrics()
        tracker.print_summary()
    """
    
    def __init__(self, fps: int = DEFAULT_FPS):
        self._fps = fps
        self._frame_time = 1.0 / fps
        
        # Состояние отслеживания
        self._ball_in_separation_zone: bool = False
        self._ball_entered_zone_time: Optional[float] = None
        self._ball_entered_zone_frame: int = 0
        self._target_position_set: bool = False
        self._paddle_movement_started: bool = False
        self._last_ball_speed: int = 0
        self._last_ball_position: tuple = (0, 0)
        self._last_target_position: Optional[float] = None
        
        # Метрики
        self._metrics = ReactionMetrics()
        self._current_event: Optional[ReactionEvent] = None
        
        # Для отладки (можно отключить)
        self._debug: bool = False
    
    def _debug_print(self, message: str) -> None:
        """Вывод отладочных сообщений."""
        if self._debug:
            print(f"[REACTION] {message}")
    
    # =========================================================================
    # Основные методы - вызываются из игрового цикла
    # =========================================================================
    
    def on_ball_enter_separation_zone(
        self,
        ball_speed: int,
        ball_position: tuple,
        frame_number: int = 0,
        separation_zone_top: int = 0,
        separation_zone_bottom: int = 0,
    ) -> None:
        """
        Вызывается, когда мяч входит в зону разделения.
        
        Args:
            ball_speed: Скорость мяча (пикселей/сек)
            ball_position: Кортеж (x, y) позиции мяча
            frame_number: Номер текущего кадра
            separation_zone_top: Верхняя граница зоны (необязательно)
            separation_zone_bottom: Нижняя граница зоны (необязательно)
        """
        if not self._ball_in_separation_zone:
            self._ball_in_separation_zone = True
            self._ball_entered_zone_time = time.time()
            self._ball_entered_zone_frame = frame_number
            self._last_ball_speed = ball_speed
            self._last_ball_position = ball_position
            self._paddle_movement_started = False
            
            # Создаём новое событие
            self._current_event = ReactionEvent(
                ball_entered_zone_time=self._ball_entered_zone_time,
                ball_speed=ball_speed,
                ball_position=ball_position,
                frame_number=frame_number,
            )
            
            self._debug_print(f"Ball entered zone: pos={ball_position}, speed={ball_speed}")
    
    def on_target_position_set(
        self,
        target_x: float,
        paddle_x: float,
        ball_speed: int,
    ) -> None:
        """
        Вызывается, когда установлена целевая позиция для платформы.
        
        Args:
            target_x: Целевая X координата платформы
            paddle_x: Текущая X координата платформы
            ball_speed: Скорость мяча
        """
        if self._ball_in_separation_zone and not self._target_position_set:
            self._target_position_set = True
            self._last_target_position = target_x
            
            # Вычисляем расстояние до цели и время до перехвата
            distance = abs(target_x - paddle_x)
            time_to_intercept = distance / max(ball_speed * 2, 1)  # *2 для скорости платформы
            
            if self._current_event:
                self._current_event.distance_to_target = distance
                self._current_event.time_to_intercept = time_to_intercept
            
            self._debug_print(f"Target set: target={target_x}, distance={distance:.1f}px")
    
    def on_paddle_movement_start(
        self,
        paddle_x: float,
        ball_speed: int,
        current_frame: int = 0,
    ) -> None:
        """
        Вызывается, когда платформа начинает движение.
        
        Args:
            paddle_x: Текущая X координата платформы
            ball_speed: Скорость мяча
            current_frame: Номер текущего кадра
        """
        if self._ball_in_separation_zone and not self._paddle_movement_started:
            movement_start_time = time.time()
            
            # Вычисляем время реакции
            if self._ball_entered_zone_time is not None:
                reaction_time_ms = (movement_start_time - self._ball_entered_zone_time) * 1000
            else:
                reaction_time_ms = 0.0
            
            self._paddle_movement_started = True
            
            if self._current_event:
                self._current_event.paddle_movement_start_time = movement_start_time
                self._current_event.reaction_time_ms = reaction_time_ms
            
            self._debug_print(f"Paddle started moving: reaction={reaction_time_ms:.1f}ms")
    
    def on_ball_intercepted(self, success: bool) -> None:
        """
        Вызывается при перехвате мяча платформой.
        
        Args:
            success: True если перехват успешный
        """
        if self._current_event:
            self._current_event.successful_intercept = success
            self._metrics.events.append(self._current_event)
            self._debug_print(f"Ball intercepted: success={success}, total={len(self._metrics.events)}")
            self._current_event = None
        
        self._reset_state()
    
    def on_ball_lost(self) -> None:
        """Вызывается при потере мяча."""
        if self._current_event:
            self._current_event.successful_intercept = False
            self._metrics.events.append(self._current_event)
            self._debug_print(f"Ball lost, total events: {len(self._metrics.events)}")
            self._current_event = None
        
        self._reset_state()
    
    def on_ball_bounce(self) -> None:
        """Вызывается при отскоке мяча (не от платформы)."""
        # Просто сбрасываем состояние зоны
        self._ball_in_separation_zone = False
        self._ball_entered_zone_time = None
        self._target_position_set = False
        self._paddle_movement_started = False
        self._last_target_position = None
    
    # =========================================================================
    # Методы для события выхода из зоны (для AI)
    # =========================================================================
    
    def on_ball_exit_separation_zone(self, ball_vel_y: float) -> None:
        """
        Вызывается, когда мяч выходит из зоны разделения.
        
        Для AI: записываем как успешный перехват (AI всегда перехватывает)
        Для человека: можно не использовать
        
        Args:
            ball_vel_y: Скорость мяча по Y (положительная = к платформе)
        """
        if self._current_event and not self._current_event.successful_intercept:
            # Если мяч движется к платформе (pos vel_y) - считаем успешным
            if ball_vel_y > 0:
                self._current_event.successful_intercept = True
            
            self._metrics.events.append(self._current_event)
            self._debug_print(f"Ball exited zone: success={self._current_event.successful_intercept}")
            self._current_event = None
        
        self._reset_state()
    
    # =========================================================================
    # Вычисление метрик
    # =========================================================================
    
    def _reset_state(self) -> None:
        """Сбрасывает состояние отслеживания."""
        self._ball_in_separation_zone = False
        self._ball_entered_zone_time = None
        self._target_position_set = False
        self._paddle_movement_started = False
        self._last_target_position = None
    
    def calculate_metrics(self) -> ReactionMetrics:
        """
        Вычисляет агрегированные метрики за игру.
        
        Returns:
            ReactionMetrics с рассчитанными значениями
        """
        events = self._metrics.events
        
        if not events:
            return self._metrics
        
        # Время реакции
        reaction_times = [e.reaction_time_ms for e in events if e.reaction_time_ms > 0]
        
        if reaction_times:
            self._metrics.total_events = len(events)
            self._metrics.avg_reaction_time_ms = statistics.mean(reaction_times)
            self._metrics.min_reaction_time_ms = min(reaction_times)
            self._metrics.max_reaction_time_ms = max(reaction_times)
            
            if len(reaction_times) > 1:
                self._metrics.std_reaction_time_ms = statistics.stdev(reaction_times)
            else:
                self._metrics.std_reaction_time_ms = 0.0
        else:
            self._metrics.total_events = len(events)
            self._metrics.avg_reaction_time_ms = 0.0
            self._metrics.min_reaction_time_ms = 0.0
            self._metrics.max_reaction_time_ms = 0.0
            self._metrics.std_reaction_time_ms = 0.0
        
        # Скорость мяча
        ball_speeds = [e.ball_speed for e in events]
        if ball_speeds:
            self._metrics.avg_ball_speed = statistics.mean(ball_speeds)
        
        # Процент успешных перехватов
        successful = sum(1 for e in events if e.successful_intercept)
        if events:
            self._metrics.intercept_success_rate = successful / len(events)
        
        # Время до перехвата
        time_to_intercept_list = [e.time_to_intercept for e in events if e.time_to_intercept > 0]
        if time_to_intercept_list:
            self._metrics.avg_time_to_intercept = statistics.mean(time_to_intercept_list)
        
        # Комплексная оценка
        self._metrics.reaction_score = self._calculate_reaction_score()
        self._metrics.relative_performance = self._calculate_relative_performance()
        self._metrics.performance_grade = self._get_performance_grade()
        
        return self._metrics
    
    def _calculate_reaction_score(self) -> float:
        """Вычисляет комплексную оценку реакции (0-100)."""
        if not self._metrics.events:
            return 0.0
        
        score = 100.0
        avg_reaction = self._metrics.avg_reaction_time_ms
        
        # Штраф за медленную реакцию
        if avg_reaction > 0:
            speed_factor = max(1.0, self._metrics.avg_ball_speed / 10.0)
            ideal_reaction = HUMAN_REACTION_TIME_AVG_MS / speed_factor
            
            if avg_reaction > ideal_reaction:
                penalty = ((avg_reaction - ideal_reaction) / ideal_reaction) * 30
                score -= min(penalty, 30.0)
        
        # Штраф за неудачные перехваты
        failure_rate = 1.0 - self._metrics.intercept_success_rate
        score -= failure_rate * 40
        
        # Штраф за нестабильность
        if self._metrics.std_reaction_time_ms > 50:
            variance_penalty = (self._metrics.std_reaction_time_ms - 50) / 50 * 10
            score -= min(variance_penalty, 10.0)
        
        return max(0.0, min(100.0, score))
    
    def _calculate_relative_performance(self) -> float:
        """Вычисляет относительную производительность."""
        if self._metrics.avg_reaction_time_ms <= 0:
            return 0.0
        
        return HUMAN_REACTION_TIME_AVG_MS / self._metrics.avg_reaction_time_ms
    
    def _get_performance_grade(self) -> str:
        """Определяет оценку производительности."""
        score = self._metrics.reaction_score
        
        if score >= 90:
            return "Отлично"
        elif score >= 70:
            return "Хорошо"
        elif score >= 50:
            return "Удовлетворительно"
        else:
            return "Плохо"
    
    def get_metrics(self) -> ReactionMetrics:
        """Возвращает текущие метрики."""
        return self._metrics
    
    def reset(self) -> None:
        """Сбрасывает все метрики для новой игры."""
        self._metrics = ReactionMetrics()
        self._current_event = None
        self._reset_state()
    
    def print_summary(self) -> None:
        """Выводит сводку метрик в консоль."""
        metrics = self.calculate_metrics()
        
        print("\n" + "=" * 50)
        print("=== Reaction Time Summary ===")
        print(f"Total Events: {metrics.total_events}")
        print(f"Avg Reaction Time: {metrics.avg_reaction_time_ms:.2f} ms")
        print(f"Min Reaction Time: {metrics.min_reaction_time_ms:.2f} ms")
        print(f"Max Reaction Time: {metrics.max_reaction_time_ms:.2f} ms")
        print(f"Intercept Success Rate: {metrics.intercept_success_rate * 100:.1f}%")
        print(f"Reaction Score: {metrics.reaction_score:.1f}")
        print(f"Performance Grade: {metrics.performance_grade}")
        print("=" * 50 + "\n")


# ============================================================================
# Фабричная функция
# ============================================================================

def create_reaction_time_tracker(fps: int = DEFAULT_FPS) -> ReactionTimeTracker:
    """Создаёт новый трекер времени реакции."""
    return ReactionTimeTracker(fps=fps)


# ============================================================================
# Пример использования для человека-игрока
# ============================================================================

if __name__ == "__main__":
    # Пример для человека (не AI)
    tracker = create_reaction_time_tracker(fps=60)
    
    # Симуляция игры
    print("Симуляция игры человека...")
    
    # Мяч входит в зону
    tracker.on_ball_enter_separation_zone(
        ball_speed=30,
        ball_position=(400, 250),
        frame_number=100
    )
    
    # Человек видит мяч и реагирует (через ~200мс)
    time.sleep(0.2)
    tracker.on_paddle_movement_start(
        paddle_x=400,
        ball_speed=30,
        current_frame=112
    )
    
    # Перехват успешный
    tracker.on_ball_intercepted(success=True)
    
    # Выводим результат
    tracker.print_summary()
```

---

## Как интегрировать

### 1. Базовый вариант (для человека-игрока)

Добавьте эти вызовы в ваш игровой цикл:

```python
# В начале игры
from reaction_tracker import create_reaction_time_tracker

tracker = create_reaction_time_tracker(fps=60)

# В игровом цикле (каждый кадр)
def update():
    # Проверяем вход мяча в зону разделения
    ball_y = ball.rect.centery
    ball_vel_y = ball.vel_y
    
    separation_zone_top = 226
    separation_zone_bottom = 540
    
    # Мяч входит в зону
    if (separation_zone_top <= ball_y <= separation_zone_bottom 
        and ball_vel_y > 0 
        and not tracker._ball_in_separation_zone):
        
        tracker.on_ball_enter_separation_zone(
            ball_speed=ball.get_speed(),
            ball_position=(ball.rect.centerx, ball_y),
            frame_number=current_frame
        )
    
    # Платформа начинает движение (проверяем по изменению позиции)
    if paddle_is_moving and tracker._ball_in_separation_zone:
        tracker.on_paddle_movement_start(
            paddle_x=paddle.rect.centerx,
            ball_speed=ball.get_speed(),
            current_frame=current_frame
        )
    
    # Мяч достигает платформы
    if ball_vel_y > 0 and ball_y >= separation_zone_bottom - 10:
        success = check_collision(ball, paddle)  # ваша функция
        tracker.on_ball_intercepted(success=success)

# В конце игры
tracker.print_summary()
```

### 2. Расширенный вариант для AI

Для AI добавьте также отслеживание выхода из зоны:

```python
# В игровом цикле
was_in_zone = tracker._ball_in_separation_zone
is_in_zone = (separation_zone_top <= ball_y <= separation_zone_bottom and ball_vel_y > 0)

# Мяч вышел из зоны - для AI это означает успешный перехват
if was_in_zone and not is_in_zone and ball_vel_y > 0:
    tracker.on_ball_exit_separation_zone(ball_vel_y)
```

---

## Интерпретация результатов

### Время реакции

| Время реакции | Категория |
|--------------|-----------|
| < 50 мс | Сверхчеловек / AI |
| 50-150 мс | Спортсмен |
| 150-250 мс | Средний человек |
| 250-400 мс | Медленный |
| > 400 мс | Очень медленный |

### Оценка производительности (Reaction Score)

| Оценка | Описание |
|--------|----------|
| 90-100 | **Отлично** - реакция как у спортсмена |
| 70-89 | **Хорошо** - средняя реакция человека |
| 50-69 | **Удовлетворительно** - есть куда улучшать |
| < 50 | **Плохо** - требует тренировки |

### Примеры вывода

```
=== Reaction Time Summary ===
Total Events: 15
Avg Reaction Time: 215.00 ms
Min Reaction Time: 180.00 ms
Max Reaction Time: 280.00 ms
Intercept Success Rate: 100.0%
Reaction Score: 85.4
Performance Grade: Хорошо
```

---

## История изменений

### Версия 1.3 (18.03.2026) - Оптимизация консольного вывода

**Изменения:**
1. Уменьшен вывод в консоль - теперь выводятся только:
   - Статистика после каждой игры (победа/поражение, очки, количество игр, винрейт)
   - Причина потери мяча с полной информацией (позиция, расстояние до цели)
2. Все отладочные сообщения перенаправлены в лог-файлы:
   - `ai/logs/{timestamp}/` - основные логи
   - `ai/ai/logs/session_{timestamp}.json` - детальные логи сессий
3. Убраны дублирующиеся сообщения "Reaction metrics saved to"

**Изменённые файлы:**
- `game/game_loop_physics_loss.py` - полная информация о потере мяча
- `game/game_loop_physics_paddle.py` - отладка в лог
- `game/game_loop_physics.py` - отладка в лог
- `ai/ai_player_ball_tracking.py` - отладка в лог
- `ai/reaction_time_metrics.py` - отладка в лог
- `ai/strategy/zone_handler.py` - отладка в лог
- `ai/strategy/paddle_movement.py` - отладка в лог
- `ai/ai_player_zones.py` - отладка в лог

**Пример консольного вывода:**
```
=== STATISTICS ===
Результат: ПОБЕДА | Очки: 2450 | Игр: 15 | Побед: 10 | Винрейт: 66.7%
Время игры: 45.2 сек | Скорость мяча: 30

[BALL LOST] Мяч слева: offset=-102px, расст. до цели=30px
[BALL LOST] Мяч справа: offset=114px, расст. до цели=144px

Reaction metrics: avg=0.4ms, min=0.1ms, max=1.2ms
```

---

### Версия 1.2 (18.03.2026) - Исправления багов и улучшения

**Исправления:**
1. Исправлена критическая ошибка в [`ai/ai_player_ball_tracking.py`](ai/ai_player_ball_tracking.py:53) - недостижимый код после return
2. Удалены избыточные print() из [`utils/logging.py`](utils/logging.py) - класс ReactionTimeTracker
3. Изменён формат отображения reaction в HUD: 3 знака после запятой

**Изменённые файлы:**
- `ai/ai_player_ball_tracking.py`
- `ai/ai_player_debug_visualization.py`
- `utils/logging.py`

---

### Версия 1.1 (18.03.2026) - Исправление бага successful_intercept: null

**Проблема:**
Система метрик записывала события с `successful_intercept: null`, что приводило к неправильному расчёту процента успешных перехватов (всегда 0%).

**Причина:**
1. Метод `on_ball_bounce()` вызывался только при `training_mode=True`
2. События не добавлялись в список при выходе мяча из зоны разделения
3. Глобальная переменная `_last_in_zone` не сбрасывалась между играми

**Исправления:**
1. В [`game/game_loop_physics_paddle.py`](game/game_loop_physics_paddle.py:271) исправлен вызов `on_ball_bounce()` - теперь вызывается корректный метод
2. В [`ai/reaction_time_metrics.py`](ai/reaction_time_metrics.py:39) функция `integrate_with_game_state()` теперь корректно добавляет события в список при выходе мяча из зоны
3. Добавлен сброс `_last_in_zone` при рестарте игры

**Отладочный вывод:**
Для диагностики добавлены сообщения с префиксом `[INTEGRATE]` и `[REACTION]` в консоль.

---

## Частые вопросы

### 1. Почему для AI показывает 0-5 мс?
Это нормально! AI мгновенно предсказывает траекторию и начинает движение. Это демонстрирует преимущество AI над человеком.

### 2. Нужно ли отслеживать on_ball_exit_separation_zone для человека?
Нет, для человека-игрока это не нужно. Достаточно вызывать `on_ball_intercepted()` при столкновении мяча с платформой.

### 3. Как настроить зону разделения?
Измените константы:
```python
SEPARATION_ZONE_TOP = 200      # Подстройте под разрешение экрана
SEPARATION_ZONE_BOTTOM = 540    # Позиция вашей платформы
```

### 4. Работает ли с разными FPS?
Да, класс использует `time.time()` для измерения времени, поэтому независит от FPS.

### 5. Что означает successful_intercept: null в логах?
Это означает, что событие было создано, но система не получила информации о результате перехвата (отскок или потеря мяча). Это баг, который был исправлен в версии 1.1.

---

## Заметки для адаптации под другой проект

1. ** pygame.Rect** - Замените на ваш объект мяча
2. ** separation_zone_top/bottom** - Настройте под разрешение вашего экрана  
3. ** ball.vel_y** - Замените на ваш способ получения скорости
4. ** paddle.rect.centerx** - Замените на ваш способ получения позиции платформы

Код не зависит от конкретной библиотеки (pygame, ursina, и т.д.) -只需要 передавайте правильные数值.
