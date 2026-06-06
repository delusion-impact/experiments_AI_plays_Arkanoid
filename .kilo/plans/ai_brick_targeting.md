# План доработки AI: прицеливание в блоки (Brick Targeting)

## 1. Текущее состояние

AI использует статическую формулу (game_loop_ai.py:178-188):
```python
offset_px = min(35, max(15, 15 + (50 - bricks_count) * 0.4))
if ball.vel_x >= 0:
    target_x = landing_x - offset_px  # смещение влево → отскок вправо
else:
    target_x = landing_x + offset_px  # смещение вправо → отскок влево
```

**Проблема**: AI не проверяет, попадёт ли мяч в блок после отскока. Offset фиксирован и не адаптируется под расположение блоков.

## 2. Цель

AI должен:
1. Симулировать post-bounce траекторию для разных позиций платформы
2. Выбирать позицию, при которой траектория заканчивается в блоке
3. Использовать исторические данные (успешные/неуспешные прицеливания)
4. Обучаться: запоминать какие позиции работают в каких ситуациях
5. Падать на статическую формулу, если ни одна позиция не попадает в блок

## 3. Архитектура решения

### 3.1. Новый модуль `ai/trajectory/trajectory_optimizer.py`

```python
class TrajectoryOptimizer:
    """
    Оптимизатор траектории: подбирает позицию платформы для попадания в блок.
    """
    
    def __init__(self, predictor: TrajectoryPredictor):
        self.predictor = predictor
        self._history: Dict[str, Any] = {}  # обучение
    
    def find_optimal_paddle_position(
        self, game_state: GameState, landing_x: float,
        bricks: List[pygame.Rect]
    ) -> float:
        """
        Находит оптимальную позицию платформы.
        
        1. Генерирует кандидаты: landing_x ± [5, 10, 15, 20, 25, 30, 35]px
        2. Для каждого кандидата симулирует post-bounce траекторию
        3. Проверяет, пересекает ли траектория блок
        4. Выбирает кандидата с максимальным hits_count
        5. Если hits_count == 0: fallback на статическую формулу
        
        Returns:
            float: оптимальный paddle_center_x
        """
```

### 3.2. Алгоритм оптимизации

```
function find_optimal_paddle_position(landing_x, game_state, bricks):
    static_target = calculate_static_target(landing_x, game_state)  # текущая формула
    
    if len(bricks) == 0:
        return static_target  # нет блоков — нечего оптимизировать
    
    candidates = generate_candidates(landing_x, game_state.ball_velocity.x)
    best_target = static_target
    best_hits = -1
    
    for candidate in candidates:
        paddle_center_x = candidate
        hits = simulate_and_count_brick_hits(game_state, landing_x, paddle_center_x, bricks)
        
        if hits > best_hits:
            best_hits = hits
            best_target = candidate
    
    if best_hits <= 0:
        best_target = static_target  # fallback
    
    save_to_history(game_state, best_target, best_hits > 0)
    return best_target
```

### 3.3. Генерация кандидатов

```python
def generate_candidates(landing_x: float, ball_vel_x: float) -> List[float]:
    """
    Генерирует позиции платформы для проверки.
    
    Базовое направление: определяется ball_vel_x (как в статической формуле).
    Кандидаты: от landing_x ± 5 до landing_x ± 35 с шагом 5px.
    Дополнительно: landing_x ± 0 (центр) и статический target.
    
    Returns:
        List[float]: отсортированные кандидаты
    """
    candidates = set()
    candidates.add(landing_x)  # центр
    
    for offset in range(5, 36, 5):
        if ball_vel_x >= 0:
            candidates.add(landing_x - offset)  # справа от центра → отскок вправо
        else:
            candidates.add(landing_x + offset)  # слева от центра → отскок влево
    
    # Обратное направление (на случай если блоки только с другой стороны)
    for offset in range(5, 36, 5):
        if ball_vel_x >= 0:
            candidates.add(landing_x + offset)  # слева от центра → отскок влево
        else:
            candidates.add(landing_x - offset)  # справа от центра → отскок вправо
    
    # Фильтрация по границам экрана
    half = PADDLE_WIDTH // 2
    valid = [c for c in candidates if half <= c <= SCREEN_WIDTH - half]
    
    # Сортировка: ближайшие к landing_x первыми
    return sorted(valid, key=lambda x: abs(x - landing_x))
```

### 3.4. Симуляция post-bounce и проверка блоков

```python
def simulate_and_count_brick_hits(
    game_state: GameState, landing_x: float,
    paddle_center_x: float, bricks: List[pygame.Rect]
) -> int:
    """
    Симулирует post-bounce траекторию для paddle_center_x.
    Считает, сколько блоков пересекает траектория.
    
    Returns:
        int: количество блоков, в которые попадает мяч
    """
    from ai.game_state import Point as GSPoint
    from ai.trajectory.ball_simulation import BALL_RADIUS
    
    paddle_top_y = (
        game_state.paddle_position.y - PADDLE_HEIGHT // 2 - BALL_RADIUS
    )
    bounce_pt = GSPoint(landing_x, paddle_top_y)
    
    post_traj = self.predictor.predict_after_bounce_trajectory(
        game_state, bounce_pt, landing_x,
        paddle_center_x=paddle_center_x,
    )
    if not post_traj:
        return 0
    
    hits = 0
    for pt in post_traj:
        for brick in bricks:
            if (brick.left - BALL_RADIUS <= pt.x <= brick.right + BALL_RADIUS
                and brick.top - BALL_RADIUS <= pt.y <= brick.bottom + BALL_RADIUS):
                hits += 1
                break  # один блок за раз
        if hits > 0:
            break  # достаточно первого попадания
    return 1 if hits > 0 else 0
```

### 3.5. Обучение (Learning System)

```python
def save_to_history(self, game_state: GameState, target: float, success: bool):
    """
    Сохраняет результат в историю для обучения.
    
    Ключ: комбинация (bricks_pattern_hash, ball_velocity_x, landing_x_zone)
    Значение: (target, success)
    
    При следующем похожем сценарии: используем исторически успешный target.
    """
    key = self._make_key(game_state)
    if key not in self._history:
        self._history[key] = {"attempts": [], "success_rate": 0.0}
    
    entry = self._history[key]
    entry["attempts"].append((target, success))
    
    # Скользящее окно: последние 20 попыток
    if len(entry["attempts"]) > 20:
        entry["attempts"] = entry["attempts"][-20:]
    
    successes = sum(1 for _, s in entry["attempts"] if s)
    entry["success_rate"] = successes / len(entry["attempts"])

def get_historical_best(self, game_state: GameState) -> Optional[float]:
    """
    Возвращает исторически лучшую позицию для похожей ситуации.
    
    Returns:
        Optional[float]: лучший target или None
    """
    key = self._make_key(game_state)
    if key not in self._history:
        return None
    
    entry = self._history[key]
    if entry["success_rate"] < 0.3:
        return None  # недостаточно успешна
    
    # Находим самый успешный target
    target_counts = {}
    for target, success in entry["attempts"]:
        if target not in target_counts:
            target_counts[target] = {"success": 0, "total": 0}
        target_counts[target]["total"] += 1
        if success:
            target_counts[target]["success"] += 1
    
    best_target = None
    best_rate = 0
    for target, stats in target_counts.items():
        rate = stats["success"] / stats["total"]
        if rate > best_rate:
            best_rate = rate
            best_target = target
    
    return best_target if best_rate >= 0.5 else None

def _make_key(self, game_state: GameState) -> str:
    """
    Создаёт ключ для истории на основе текущего состояния.
    
    Компоненты:
    - Количество блоков (пул)
    - Позиция blocks (hash ближайших блоков)
    - Направление мяча (vel_x знак)
    """
    bricks_hash = hash(tuple(
        (b.left, b.top, b.right, b.bottom)
        for b in game_state.remaining_bricks
    ))
    vel_x_sign = 1 if game_state.ball_velocity.x >= 0 else -1
    return f"{bricks_hash}_{vel_x_sign}"
```

## 4. Файлы для изменений

### 4.1. Новый файл: `ai/trajectory/trajectory_optimizer.py`
Содержит `TrajectoryOptimizer` с методами оптимизации и обучения.

### 4.2. Изменения: `game/game_loop_ai.py`
- В `update_ai_paddle_movement()` заменить статический offset на вызов `TrajectoryOptimizer.find_optimal_paddle_position()`
- Подавать `bricks` (актуальный список блоков) в оптимизатор

### 4.3. Изменения: `ai/ai_player.py`
- Добавить `self.trajectory_optimizer: TrajectoryOptimizer`
- Инициализировать в `__init__` или при первом использовании

### 4.4. Изменения: `ai/trajectory/trajectory_prediction.py`
- Добавить метод `simulate_post_bounce_for_position()` — публичный интерфейс для симуляции с конкретной позицией платформы

### 4.5. Тесты: `tests/test_trajectory_optimizer.py`

## 5. Порядок реализации

### Шаг 1: Базовый оптимизатор (без обучения)
- Реализовать `TrajectoryOptimizer` без истории/обучения
- Только генерация кандидатов + симуляция + выбор лучшего
- Заменить статическую формулу в `update_ai_paddle_movement`
- Проверить, что AI выбирает правильную позицию

### Шаг 2: Интеграция с игрой
- Подать `bricks` в оптимизатор
- Проверить, что оптимизация не тормозит игру (ограничить количество кандидатов)
- Добавить кэширование результатов симуляции

### Шаг 3: Обучение
- Реализовать сохранение истории
- Реализовать выбор из истории
- Реализовать персистентность (сохранение/загрузка)

### Шаг 4: Оптимизация производительности
- Кэшировать post-bounce симуляции (чтобы не пересчитывать для одного кандидата)
- Параллельная симуляция (если кандидатов много)
- Приоритизация кандидатов (ближайшие к текущей позиции первыми)

## 6. Тесты

### 6.1. Unit-тесты

```python
def test_generate_candidates():
    """Проверить генерацию кандидатов"""
    cand = generate_candidates(400, 1)  # vel_x >= 0
    assert 365 in cand  # 400 - 35
    assert 400 in cand  # центр
    assert 435 in cand  # обратное направление

def test_find_optimal_position_no_bricks():
    """Без блоков — fallback на статическую формулу"""
    opt = TrajectoryOptimizer(predictor)
    result = opt.find_optimal_paddle_position(gs, 400, [])
    assert result == static_target(gs, 400)

def test_find_optimal_position_hits_brick():
    """С блоками — выбирает позицию, попадающую в блок"""
    bricks = [pygame.Rect(300, 100, 60, 20)]  # один блок слева
    gs.ball_velocity.x = -1  # мяч справа → отскок влево
    result = opt.find_optimal_paddle_position(gs, 400, bricks)
    # Должен выбрать позицию, где отскок идёт ВЛЕВО к блоку
    assert result > 400  # offset вправо → отскок влево

def test_simulate_and_count_hits():
    """Проверить подсчёт попаданий"""
    gs = create_test_game_state()
    bricks = [pygame.Rect(300, 100, 60, 20)]
    hits = simulate_and_count_brick_hits(gs, 400, 430, bricks)
    assert isinstance(hits, int)

def test_history_learning():
    """Проверить, что история запоминает успешные позиции"""
    opt = TrajectoryOptimizer(predictor)
    gs = create_test_game_state_with_bricks()
    # Первый вызов: нет истории
    result1 = opt.find_optimal_paddle_position(gs, 400, bricks)
    # Сохраняем успех
    opt.save_to_history(gs, result1, True)
    # Второй вызов: использует историю
    result2 = opt.find_optimal_paddle_position(gs, 400, bricks)
    assert result2 == result1  # должен выбрать ту же (успешную)
```

### 6.2. Интеграционные тесты

```python
def test_ai_actually_hits_bricks():
    """Запустить AI на N раундов, проверить что блоки разбиваются"""
    ...

def test_no_performance_degradation():
    """Проверить, что оптимизация не замедляет игру"""
    ...

def test_fallback_on_static():
    """Проверить fallback когда ни одна позиция не попадает в блок"""
    ...
```

## 7. Критерии готовности

1. AI выбирает позицию платформы, при которой post-bounce траектория попадает в блок
2. Если ни одна позиция не попадает в блок — fallback на статическую формулу
3. История обучения сохраняется и используется
4. Производительность: оптимизация не вызывает заметных лагов
5. Все тесты проходят
6. Нет регрессии: базовое поведение AI (перехват мяча) не сломано
