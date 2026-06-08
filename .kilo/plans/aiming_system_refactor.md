# План: Переработка системы прицеливания

## Результаты геометрического расчёта

| Параметр | Значение |
|---|---|
| Поле | 800×600 px |
| Paddle Y (верх) | 540 px |
| Paddle half-width | 60 px (offset -0.88..0.88) |
| Самый низкий блок | y≈200 (5 рядов, default) |
| **Мин. угол правого края** | **28°** (покрывает y=202) |
| **Макс. угол левого края** | **152°** (покрывает y=202) |
| Реальный span | 62° на половину |
| Оптимальная paddle_width | 124 px (текущая 120 — подходит) |

Диапазон 10°–170°, предложенный вами, даёт углы, достающие до y=428 — где нет блоков. 28°/152° — минимально необходимые.

---

## Фаза 1. Новая физика отскока

### 1.1. Новые константы в `game/game_config.py`
Заменить:
```python
PADDLE_ZONE_CENTER_K = 0.20
PADDLE_ZONE_OUTER_K = 0.60
```
На:
```python
PADDLE_ANGLE_RIGHT_CENTER = 89.0   # градусов от оси X, почти вертикально (offset→0+)
PADDLE_ANGLE_RIGHT_EDGE = 28.0    # градусов, пологий угол (offset→0.88)
PADDLE_ANGLE_LEFT_CENTER = 91.0   # градусов, почти вертикально (offset→0-)
PADDLE_ANGLE_LEFT_EDGE = 152.0   # градусов, пологий налево (offset→-0.88)
PADDLE_ANGLE_SPAN = 62.0          # span на половину: 90-28 = 62
PADDLE_OFFSET_MAX = 0.88          # макс offset (безопасность от вылета)
PADDLE_CENTER_GAP = 0.01          # gap у центра, offset в ±0.01 не используется
```
Удалить устаревшие `PADDLE_ZONE_*_RATIO`.

### 1.2. Изменить `_apply_bounce_angle` в `game/game_loop_physics_paddle_bounce_core.py`

Замена логики:
```python
# Вместо k = 0.20 + |offset|/0.88 * 0.40, vel_x = ...speed*k...
# Новая логика:
speed = ball.get_speed()
abs_offset = min(abs(offset), PADDLE_OFFSET_MAX)

if offset >= PADDLE_CENTER_GAP:
    # Правая половина: угол от 89° (центр) до 28° (край)
    angle_deg = PADDLE_ANGLE_RIGHT_CENTER - (abs_offset / PADDLE_OFFSET_MAX) * PADDLE_ANGLE_SPAN
elif offset <= -PADDLE_CENTER_GAP:
    # Левая половина: угол от 91° (центр) до 152° (край)
    angle_deg = PADDLE_ANGLE_LEFT_CENTER + (abs_offset / PADDLE_OFFSET_MAX) * (PADDLE_ANGLE_LEFT_EDGE - 90)
else:
    # Gap у центра — не используется, принудительно уводим к краю
    angle_deg = PADDLE_ANGLE_RIGHT_CENTER if ball._last_vel_x >= 0 else PADDLE_ANGLE_LEFT_CENTER

angle_rad = math.radians(angle_deg)
ball.vel_x = int(speed * math.cos(angle_rad))
ball.vel_y = -int(speed * math.sin(angle_rad))
ball._just_bounced = True
```

Удалить:
- Старую формулу `k = PADDLE_ZONE_CENTER_K + ...`
- Проверки `min_horizontal_speed`
- Проверки `last_vel_x <= 1`
- Упростить: скорость сохраняется полностью, модуль |V| не меняется.

---

## Фаза 2. Обновить симуляцию (совпадает с реальной физикой)

### 2.1. `ai/trajectory/ball_simulation.py:_handle_paddle_collision()`
Заменить ту же логику с k на новую угловую:
- Импортировать константы из `game_config`
- Заменить `relative_offset → k → sim_vel.x` на `offset → angle → vel_x, vel_y`
- Удалить `brick_ratio`, `min_horizontal_speed`, `last_vel_x` блоки

### 2.2. `ai/trajectory/trajectory_prediction.py:_calculate_bounce_velocity_x()`
Переименовать в `_calculate_bounce_velocity()` (теперь возвращает Point(vel_x, vel_y)).
Аналогичная замена k → angle.

### 2.3. `predict_after_bounce_trajectory()`
Обновить вызов `_calculate_bounce_velocity_x` на новую сигнатуру.

---

## Фаза 3. Переработать систему прицеливания

### 3.1. `ai/targeting/offset_calculations.py`

Заменить логику `calculate_optimal_offset`:
```python
# Текущая (неверная): offset = atan2(delta_x, delta_y) / atan(0.60)
# Новая (обратная): desired_angle → offset

target_angle_deg = math.degrees(math.atan2(delta_y, delta_x))
# delta_x = brick_center_x - bounce_x (положительный для блоков справа)
# delta_y = paddle_y - brick_y (всегда положительный)

if delta_x >= 0:
    # Блок справа: target_angle от 90° (вертикально) до 28° (горизонтально)
    # offset = 0 → 90°, offset = 0.88 → 28°
    # angle от 90 вниз до 28
    target_clamped = max(PADDLE_ANGLE_RIGHT_EDGE, min(89.0, target_angle_deg))
    offset = (89.0 - target_clamped) / PADDLE_ANGLE_SPAN * PADDLE_OFFSET_MAX
else:
    # Блок слева: target_angle от 91° (вертикально) до 152° (горизонтально)
    target_clamped = max(91.0, min(PADDLE_ANGLE_LEFT_EDGE, target_angle_deg))
    offset = -(target_clamped - 91.0) / (PADDLE_ANGLE_LEFT_EDGE - 91.0) * PADDLE_OFFSET_MAX
```

Удалить:
- `MAX_ANGLE_RAD = math.atan(0.60)` (больше не нужно)
- `ANGLE_CALCULATION_DISTANCE`
- `SAME_DIRECTION_MULTIPLIER`, `OPPOSITE_DIRECTION_MULTIPLIER`
- Поправить _calculate_offset_for_last_brick по той же логике

### 3.2. `ai/targeting/position_calculator.py`
- `optimal_position = landing_x - (offset * paddle_half_width)` — эта формула остаётся.
- Проверить `calculate_position_for_max_destruction`: тестовые offset надо под новый диапазон (использовать новые константы)

### 3.3. `ai/targeting/targeting_main.py:_update_visible_targets()`
Добавить тестовые offset, адаптированные под новый диапазон (например ±offset, соответствующие углам 40°, 55°, 70°).

---

## Фаза 4. Очистка и тестирование

### 4.1. Удалить устаревшее
- `PADDLE_ZONE_LEFT_RATIO`, `PADDLE_ZONE_CENTER_RATIO`, `PADDLE_ZONE_RIGHT_RATIO` из `game_config.py`
- Константы `PADDLE_ZONE_CENTER_K`, `PADDLE_ZONE_OUTER_K`
- `game/targeting_brick_zone_logic.py` (если есть)
- Проверить, нет ли других мест, использующих старые константы

### 4.2. Проверить через тесты
- `tests/ai/trajectory/test_trajectory_bounce.py` — обновить под новый угол
- `tests/ai/targeting/test_offset_calculator.py` (если есть) — обновить
- `tests/ai/test_ai_player_target_calculation.py` — проверить
- `tests/ai/test_platform_utils.py` — не затрагивается

### 4.3. Визуальная верификация
- Запустить с `debug_visualization=True`
- На экране должны отображаться:
  - Красная точка (landing_x)
  - Зелёная траектория после отскока
  - Углы должны визуально совпадать с расчётными

---

## Проверочная таблица: маппинг offset → угол → vel_x, vel_y

| Offset | Угол от X | k=vel_x/\|vel_y\| | vel_x (speed=5) | vel_y (speed=5) |
|--------|-----------|-------------------|-----------------|-----------------|
| 0.88   | 28°       | 0.53              | 4.41            | -2.35           |
| 0.44   | 58°       | 1.60              | 2.65            | -4.24           |
| 0.01   | 89°       | 57.3              | 0.09            | -5.00           |
| -0.01  | 91°       | -57.3             | -0.09           | -5.00           |
| -0.44  | 122°      | -1.60             | -2.65           | -4.24           |
| -0.88  | 152°      | -0.53             | -4.41           | -2.35           |

**Важно**: модуль скорости |V| = sqrt(vel_x² + vel_y²) = 5.0 всегда.

---

## Файлы для изменения (8 файлов)

| Файл | Изменения |
|------|-----------|
| `game/game_config.py` | Новые константы углов, удалить старые зоны |
| `game/game_loop_physics_paddle_bounce_core.py` | `_apply_bounce_angle` — угловая модель |
| `ai/trajectory/ball_simulation.py` | `_handle_paddle_collision` — угловая модель |
| `ai/trajectory/trajectory_prediction.py` | `_calculate_bounce_velocity_x` → `_calculate_bounce_velocity` |
| `ai/targeting/offset_calculations.py` | `calculate_optimal_offset` — обратная формула |
| `ai/targeting/position_calculator.py` | Проверить `calculate_position_for_max_destruction` |
| `ai/targeting/targeting_main.py` | Тестовые offset в `_update_visible_targets` |
| тесты | Обновить ожидаемые углы |
