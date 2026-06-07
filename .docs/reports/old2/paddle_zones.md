# Зоны платформы (Paddle Zones) — реализовано в 52c1ad8

## Статус: ✅ РЕАЛИЗОВАНО

| Компонент | Статус | Файл |
|-----------|--------|------|
| Константы PADDLE_ZONE_CENTER_K / PADDLE_ZONE_OUTER_K | ✅ | `game/game_config.py` |
| Игровая физика (handle_paddle_top_bounce) | ✅ | `game/game_loop_physics_paddle.py` |
| Симулятор (_handle_paddle_collision) | ✅ | `ai/trajectory/ball_simulation.py` |
| Предсказатель (_calculate_bounce_velocity_x) | ✅ | `ai/trajectory/trajectory_prediction.py` |
| AI Evaluator (_bounce_angle_for_position) | ✅ | `ai/trajectory/trajectory_evaluation.py` |

## Формула (единая для всех 4 файлов)

```python
zone_half = paddle_width / 6  # 20px при PADDLE_WIDTH=120

if offset < -zone_half:
    # RED зона — отскок влево, угол ~35°
    vel_x = -int(speed * PADDLE_ZONE_OUTER_K)  # 0.70
elif offset > zone_half:
    # BLUE зона — отскок вправо, угол ~35°
    vel_x = int(speed * PADDLE_ZONE_OUTER_K)   # 0.70
else:
    # WHITE зона — почти вертикально, угол ~11°
    direction = 1 if offset >= 0 else -1
    vel_x = direction * int(speed * PADDLE_ZONE_CENTER_K)  # 0.20
```

## Что изменилось

- **Было**: `ball.vel_x = int(offset * ball.get_speed())` — непрерывная формула
- **Стало**: дискретные зоны с фиксированными углами

## Что удалено

- `max_offset = 0.92` — больше не нужен, зоны фиксируют максимальный угол

## Углы отскока

| Зона | offset | Скорость (speed=5) | Угол |
|------|--------|-------------------|------|
| RED | < -20px | vel_x = -3 | ~31° влево |
| WHITE | \|offset\| ≤ 20px | vel_x = ±1 | ~11° |
| BLUE | > +20px | vel_x = +3 | ~31° вправо |
