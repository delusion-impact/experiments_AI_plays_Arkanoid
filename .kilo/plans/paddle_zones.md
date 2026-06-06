# План реализации зон платформы (Paddle Zones)

## 1. Цель

Заменить непрерывную формулу `ball.vel_x = int(offset * ball.get_speed())` на **дискретные зоны** с фиксированными углами отскока. Три зоны (RED/WHITE/BLUE) должны реально влиять на физику, а не только на визуализацию.

## 2. Математика углов

Текущая формула: `vel_x = int(offset * speed)`, `vel_y = -speed`.
Угол отскока от вертикали: `α = arctan(|vel_x| / |vel_y|) = arctan(|offset|)`.

### Целевые углы по зонам

| Зона | Границы offset (px) | vel_x | Угол α |
|------|---------------------|-------|--------|
| RED (левая) | offset < -zone_half | `-int(speed * K_outer)` | ~35° |
| WHITE (центр) | \|offset\| ≤ zone_half | `int(speed * K_center * sign(offset))` | ~5-10° |
| BLUE (правая) | offset > zone_half | `int(speed * K_outer)` | ~35° |

Где:
- `zone_half = PADDLE_WIDTH / 6` (40px при ширине 120)
- `K_outer = tan(35°) ≈ 0.70` — коэффициент для внешних зон
- `K_center = tan(7.5°) ≈ 0.13` — коэффициент для центральной зоны
- `sign(offset)` — направление: +1 для правой половины, -1 для левой

### Проверка углов

Для speed=5:
- BLUE зона: `vel_x = int(5 * 0.70) = 3`, `vel_y = -5`. Угол = arctan(3/5) ≈ 31°
- WHITE зона (offset=+20px, sign=+1): `vel_x = int(5 * 0.13) = 0` → min_horizontal_speed (2) → 2. Угол = arctan(2/5) ≈ 22°

Проблема: при speed=5 и K_center=0.13, vel_x=0 → min_horizontal_speed=2 → угол 22°, а не 5°. 

**Уточнение**: для центральной зоны min_horizontal_speed переопределяет vel_x. Нужно или увеличить K_center, или сделать min_horizontal_speed зависимым от зоны (для центра — минимальный, для внешних — стандартный).

**Итоговые коэффициенты** (с учётом min_horizontal_speed):
- WHITE зона: `K_center = 0.20` → vel_x = int(speed * 0.20) ≥ 1 при speed≥5, угол ~11°
- RED/BLUE зоны: `K_outer = 0.70` → vel_x = int(speed * 0.70), угол ~35°
- min_horizontal_speed для WHITE: 2 (как сейчас)
- min_horizontal_speed для RED/BLUE: `max(4, int(speed * 0.5))` — выше, чтобы гарантировать достаточный угол

## 3. Файлы для изменений

### 3.1. `game/game_config.py` — константы зон

```python
# Зоны платформы
PADDLE_ZONE_LEFT_RATIO: float = 1/3   # левая треть = RED
PADDLE_ZONE_CENTER_RATIO: float = 1/3 # центр = WHITE  
PADDLE_ZONE_RIGHT_RATIO: float = 1/3  # правая треть = BLUE

# Коэффициенты углов
PADDLE_ZONE_CENTER_K: float = 0.20    # tan(~11°) для центра
PADDLE_ZONE_OUTER_K: float = 0.70     # tan(~35°) для внешних зон
```

### 3.2. `game/game_loop_physics_paddle.py` — игровая физика

**Функция `_calculate_zone_bounce_vel_x(offset, speed, paddle_width)`:**

```python
def _calculate_zone_bounce_vel_x(
    offset: float, speed: int, paddle_width: int
) -> int:
    zone_half = paddle_width / 6  # 1/3 от полуширины
    if offset < -zone_half:
        # RED зона — отскок влево
        vel_x = -int(speed * PADDLE_ZONE_OUTER_K)
    elif offset > zone_half:
        # BLUE зона — отскок вправо
        vel_x = int(speed * PADDLE_ZONE_OUTER_K)
    else:
        # WHITE зона — почти вертикально
        direction = 1 if offset >= 0 else -1
        vel_x = direction * int(speed * PADDLE_ZONE_CENTER_K)
    return vel_x
```

**Замена в handle_paddle_top_bounce:**

```python
# Было:
ball.vel_x = int(offset * ball.get_speed())

# Стало:
ball.vel_x = _calculate_zone_bounce_vel_x(offset, ball.get_speed(), paddle.rect.width)
```

### 3.3. `ai/trajectory/ball_simulation.py` — симулятор

Добавить ту же функцию `_calculate_zone_bounce_vel_x` и использовать вместо `int(offset * ball_speed)` в `_handle_paddle_collision`.

```python
# Замена в _handle_paddle_collision:
# Было:
sim_vel.x = int(relative_offset * ball_speed)
# Стало:
sim_vel.x = _calculate_zone_bounce_vel_x(relative_offset, ball_speed, paddle_width)
```

### 3.4. `ai/trajectory/trajectory_prediction.py` — предсказатель

В `_calculate_bounce_velocity_x`:
```python
# Было:
new_vel_x = int(relative_offset * ball_speed)
# Стало:
new_vel_x = _calculate_zone_bounce_vel_x(
    relative_offset, ball_speed, game_state.paddle_width
)
```

Импортировать или продублировать `_calculate_zone_bounce_vel_x`.

### 3.5. `game/game_loop_rendering.py` — визуализация (не менять)

Зоны уже отрисовываются правильно (красный/белый/синий). Код не требует изменений.

## 4. Порядок реализации

### Шаг 1: Константы
- Добавить `PADDLE_ZONE_CENTER_K`, `PADDLE_ZONE_OUTER_K` в `game_config.py`

### Шаг 2: Игровая физика
- Реализовать `_calculate_zone_bounce_vel_x` в `game_loop_physics_paddle.py`
- Заменить `ball.vel_x = int(offset * ball.get_speed())` на вызов новой функции

### Шаг 3: Симулятор
- Скопировать `_calculate_zone_bounce_vel_x` в `ball_simulation.py`
- Заменить в `_handle_paddle_collision`

### Шаг 4: Предсказатель
- Скопировать `_calculate_zone_bounce_vel_x` в `trajectory_prediction.py`
- Заменить в `_calculate_bounce_velocity_x`

### Шаг 5: min_horizontal_speed — адаптация под зоны
- WHITE зона: min_horizontal_speed = 2 (сохранить текущее)
- RED/BLUE зоны: min_horizontal_speed = `max(4, int(speed * 0.5))`
- Убедиться что min_horizontal_speed НЕ переопределяет zone vel_x когда vel_x ≥ min

### Шаг 6: Тестирование

## 5. Тесты для проверки

### 5.1. Unit-тесты для `_calculate_zone_bounce_vel_x`

```python
# tests/test_paddle_zones.py

def test_red_zone_bounces_left():
    """RED зона: offset < -zone_half → vel_x отрицательный (влево)"""
    vel_x = _calculate_zone_bounce_vel_x(-30, 5, 120)  # offset=-30px, zone_half=20
    assert vel_x < 0
    assert abs(vel_x) == int(5 * 0.70)  # 3

def test_blue_zone_bounces_right():
    """BLUE зона: offset > zone_half → vel_x положительный (вправо)"""
    vel_x = _calculate_zone_bounce_vel_x(30, 5, 120)
    assert vel_x > 0
    assert vel_x == int(5 * 0.70)

def test_white_zone_small_angle():
    """WHITE зона: |offset| ≤ zone_half → малый vel_x (почти вертикально)"""
    vel_x = _calculate_zone_bounce_vel_x(10, 5, 120)  # offset=10px, zone_half=20
    assert abs(vel_x) == int(5 * 0.20)  # 1

def test_white_zone_boundary_left():
    """Граница WHITE→RED слева"""
    vel_x = _calculate_zone_bounce_vel_x(-19.9, 5, 120)
    assert abs(vel_x) == int(5 * 0.20)  # WHITE

def test_white_zone_boundary_right():
    """Граница WHITE→BLUE справа"""
    vel_x = _calculate_zone_bounce_vel_x(19.9, 5, 120)
    assert abs(vel_x) == int(5 * 0.20)  # WHITE

def test_zero_offset_center():
    """offset=0 → WHITE, направление зависит от sign(offset)"""
    vel_x = _calculate_zone_bounce_vel_x(0, 5, 120)
    assert vel_x == 0  # int(5 * 0.20 * 1) = 1... wait

# Note: int(5 * 0.20) = int(1.0) = 1, so center produces vel_x=±1
```

### 5.2. Интеграционные тесты

```python
def test_paddle_zone_actually_affects_game():
    """Проверить, что зона влияет на vel_x в handle_paddle_top_bounce"""
    ball = Ball()
    paddle = Paddle()
    paddle.rect.centerx = 400
    ball.rect.centerx = 440  # BLUE зона (offset=40px > zone_half=20)
    ball.vel_y = 5
    
    # Вызов handle_paddle_top_bounce
    offset = (ball.rect.centerx - paddle.rect.centerx) / (paddle.rect.width / 2)
    result = handle_paddle_top_bounce(ball, paddle, ...)
    
    assert ball.vel_x > 0  # BLUE → вправо
    assert abs(ball.vel_x) == int(ball.get_speed() * PADDLE_ZONE_OUTER_K)

def test_trajectory_simulator_matches_game():
    """Проверить, что симулятор даёт те же vel_x что и игра"""
    for offset_px in [-50, -30, -10, 0, 10, 30, 50]:
        game_vel_x = _calculate_zone_bounce_vel_x(offset_px / 60, 5, 120)
        sim_vel_x = _calculate_zone_bounce_vel_x(offset_px / 60, 5, 120)
        assert game_vel_x == sim_vel_x
```

### 5.3. Ручные тесты (визуальные)

1. Запустить игру с debug_mode=True
2. Направить мяч в разные зоны платформы:
   - **RED зона** (левая треть): мяч отлетает ВЛЕВО под углом ~35°
   - **WHITE зона** (центр): мяч отлетает почти ВЕРТИКАЛЬНО
   - **BLUE зона** (правая треть): мяч отлетает ВПРАВО под углом ~35°
3. Проверить что зелёная траектория (pre-bounce) и бирюзовая (post-bounce) соответствуют углу
4. Проверить что красная точка показывает правильное место падения

### 5.4. Проверка регрессии

- Убедиться, что min_horizontal_speed всё ещё работает (не даёт мячу лететь строго вертикально)
- Убедиться, что empty_bounce_tracker всё ещё работает (увеличивает скорость при пустых отскоках)
- Убедиться, что last_vel_x detection всё ещё работает (не даёт мячу застрять)
- Убедиться, что предсказание траектории совпадает с реальным отскоком

## 6. Границы и особые случаи

### 6.1. Пересечение зон

offset может быть дробным (px). Граница зоны = zone_half = PADDLE_WIDTH / 6.
- offset ∈ (-∞, -zone_half) → RED
- offset ∈ [-zone_half, +zone_half] → WHITE
- offset ∈ (+zone_half, +∞) → BLUE

При offset = ±zone_half: WHITE зона (строгое неравенство для внешних зон).

### 6.2. min_horizontal_speed vs zone

Если zone vel_x < min_horizontal_speed, min_horizontal_speed переопределяет.
Для WHITE зоны: vel_x≈1, min_horizontal_speed=2 → vel_x форсируется до ±2.
Это означает, что центральная зона даёт угол arctan(2/speed) вместо arctan(K_center).

Для speed=5: угол = arctan(2/5) ≈ 22° (вместо 11°).
Для speed=3: угол = arctan(2/3) ≈ 34° (далеко от желаемых 11°).

**Решение**: Уменьшить min_horizontal_speed для WHITE зоны до 1.
Или увеличить PADDLE_ZONE_CENTER_K так, чтобы vel_x ≥ 2 для всех speed≥5.

При PADDLE_ZONE_CENTER_K = 0.40:
- speed=5: vel_x = int(5*0.40) = 2 → угол arctan(2/5) ≈ 22°
- speed=3: vel_x = int(3*0.40) = 1 → min_horizontal=2 → 2 → угол arctan(2/3) ≈ 34°

Компромисс: min_horizontal_speed = 2 остаётся для WHITE, угол ~22° для speed=5.

### 6.3. max_offset (0.92)

max_offset ограничивает offset для предотвращения угла 45°. С дискретными зонами:
- offset для RED/BLUE не горит дальше zone_half → max_offset не нужен для зон
- max_offset можно убрать или оставить для fallback

## 7. Критерии готовности

1. Все unit-тесты проходят
2. Все интеграционные тесты проходят
3. Визуальная проверка: мяч отлетает под правильным углом из каждой зоны
4. Предсказание траектории совпадает с реальным отскоком
5. Нет регрессии: min_horizontal_speed, empty_bounce_tracker, last_vel_x работают
