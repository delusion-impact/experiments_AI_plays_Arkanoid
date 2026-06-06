# Анализ изменений расчёта и отображения траектории мяча

## 1. Вводная информация

| Параметр | Значение |
|---|---|
| Рабочий коммит (траектория отображается корректно) | `857d46b` — "feat: adaptive min_horizontal_speed — Option A" |
| Сломанный коммит (траектория сломана) | `b666472` — "fix: sync trajectory predictor min_horizontal with game (adaptive formula)" |
| Текущий коммит (HEAD) | `1c9a418` — "refactor(physics): consolidate physics modules and improve trajectory prediction" |
| Всего коммитов между рабочим и HEAD | 17 |

### 1.1. Файлы, связанные с траекторией (полный список)

```
ai/trajectory/ball_simulation.py           ← симуляция физики мяча (основной)
ai/trajectory/trajectory_prediction.py     ← предсказание траектории (фасад)
ai/trajectory/trajectory_cache.py          ← кэширование результатов
ai/ai_player_debug_visualization.py        ← отрисовка траектории (зелёная/бирюзовая/красная точка)
game/game_loop_physics_paddle.py           ← физика отскока от платформы (эталон)
game/game_loop_ai.py                       ← AI-управление, вызов predict_paddle_intersection
game/game_loop_rendering.py                ← синхронизация game_state перед отрисовкой
game/game_config.py                        ← конфигурация (BRICK_ROWS/COLS влияют на bricks_count)
game/PyGameBall.py                         ← главный цикл, диагностика траектории (Space)
game/game_models.py                        ← Ball.bounce_vertical, Ball.reset
game/game_rendering.py                     ← HUD
```

---

## 2. Рабочее состояние (коммит `857d46b`)

### 2.1. Расчёт `min_horizontal_speed` — КЛЮЧЕВОЕ РАСХОЖДЕНИЕ

В рабочем коммите **расчёт `min_horizontal_speed` в симуляторе траектории НЕ СОВПАДАЛ с игровой физикой**, но траектория при этом отображалась корректно:

**`game/game_loop_physics_paddle.py` (игровая физика, эталон):**
```python
# Адаптивный: зависит от количества оставшихся блоков
brick_ratio = 1 - len(bricks) / 50 if bricks else 1
min_horizontal_speed = max(2, int(ball.get_speed() * (0.5 + 0.3 * brick_ratio)))
```

**`ai/trajectory/ball_simulation.py` (симулятор):**
```python
# Простой: всегда max(2, speed//2)
min_horizontal_speed = max(2, ball_speed // 2)
```

**`ai/trajectory/trajectory_prediction.py` (предсказатель):**
```python
# Простой: всегда max(2, ball_speed // 2)
min_horizontal_speed = max(2, ball_speed // 2)
```

### 2.2. Параметры `game_config.py`

```python
BRICK_ROWS: int = 5
BRICK_COLS: int = 10
MIN_BRICKS_PER_LEVEL: int = 10
MAX_BRICKS_PER_LEVEL: int = 50
```

Итого: стандартный уровень — **50 кирпичей**.

### 2.3. Логика отрисовки траектории

Визуализация траектории в `ai_player_debug_visualization.py:_draw_predicted_trajectory`:
1. **Зелёные точки** — полёт мяча до платформы (pre-bounce), берутся из `get_optimized_trajectory()`
2. **Бирюзовые точки** — полёт после отскока (post-bounce), пересчитываются через `predict_after_bounce_trajectory()`
3. **Красная точка** — пересечение с платформой, из `predict_paddle_intersection()`
4. Отображается только когда `ball.velocity.y > 0` (мяч летит вниз) и `debug_mode=True`

### 2.4. Что было правильно

- Симулятор использовал упрощённую формулу `max(2, speed//2)` — она не зависела от количества кирпичей
- При 50 кирпичах: `max(2, 5//2) = max(2, 2) = 2`. В то время как игра: `max(2, int(5*(0.5+0.3*0))) = max(2, 2) = 2` — значения совпадали, поэтому баг не проявлялся
- При уменьшении количества кирпичей (в процессе игры) формула игры давала `min_horizontal_speed = max(2, int(5*(0.5+0.3*(1-bricks_rem/50))))`, что росло до ~4, а симулятор оставался на 2 — траектория РАСХОДИЛАСЬ с реальностью

---

## 3. Момент поломки (коммит `b666472`)

### 3.1. Что было изменено

#### 3.1.1. `ai/trajectory/ball_simulation.py` — Добавлен bricks_count, адаптивная формула

**До (857d46b):** функция `simulate_ball_trajectory` не принимала `bricks_count`, вызов `_handle_paddle_collision` без `bricks_count`.

**После (b666472):**
```python
# ball_simulation.py:34 (NEW)
bricks_count = len(game_state.remaining_bricks) if game_state.remaining_bricks else 50
# ...
_handle_paddle_collision(
    next_x, next_y, sim_vel, paddle_x, paddle_y, paddle_width,
    screen_width, ball_speed, bricks_count  # ← NEW параметр
)
```

**Сигнатура `_handle_paddle_collision` изменена:**
```python
def _handle_paddle_collision(
    ..., bricks_count: int = 50  # ← NEW параметр
) -> Tuple[bool, float, float, Point]:
```

**Формула изменена:**
```python
# Было:
min_horizontal_speed = max(2, ball_speed // 2)

# Стало:
brick_ratio = 1 - bricks_count / 50 if bricks_count > 0 else 0
min_horizontal_speed = max(2, int(ball_speed * (0.5 + 0.3 * brick_ratio)))
```

**НАПРАВЛЕНИЕ отскока (screen centre vs offset):**
```python
# Было: направление от центра экрана
if next_x < screen_width // 2:
    sim_vel.x = min_horizontal_speed
else:
    sim_vel.x = -min_horizontal_speed

# Стало: направление от offset (центр платформы)
should_go_right = relative_offset >= 0
sim_vel.x = min_horizontal_speed if should_go_right else -min_horizontal_speed
```

#### 3.1.2. `ai/trajectory/trajectory_prediction.py` — Адаптивная формула

```python
# Было:
min_horizontal_speed = max(2, ball_speed // 2)
if bounce_x < self.screen_width // 2:
    new_vel_x = min_horizontal_speed
else:
    new_vel_x = -min_horizontal_speed

# Стало:
bricks_count = len(game_state.remaining_bricks) if game_state.remaining_bricks else 50
brick_ratio = 1 - bricks_count / 50 if bricks_count > 0 else 0
min_horizontal_speed = max(2, int(ball_speed * (0.5 + 0.3 * brick_ratio)))
if bounce_x < self.screen_width // 2:  # ← пока ещё screen-based
    new_vel_x = min_horizontal_speed
else:
    new_vel_x = -min_horizontal_speed
```

**ВАЖНО:** В `trajectory_prediction.py` направление осталось **screen-based** (по центру экрана), а в `ball_simulation.py` стало **offset-based** (по центру платформы). Это РАССОГЛАСОВАНИЕ между симулятором и предсказателем.

#### 3.1.3. `game/game_config.py` — Уменьшение количества кирпичей

```python
BRICK_ROWS: int = 1       # было 5
BRICK_COLS: int = 5       # было 10
MIN_BRICKS_PER_LEVEL = 3  # было 10
MAX_BRICKS_PER_LEVEL = 5  # было 50
```

### 3.2. Проблемы, внесённые этим коммитом

#### Проблема A: Разное направление для min_horizontal_speed
- `ball_simulation.py`: offset-based (`should_go_right = relative_offset >= 0`)
- `trajectory_prediction.py`: screen-based (`bounce_x < screen_width // 2`)
- `game_loop_physics_paddle.py`: offset-based (`direction = 1 if offset >= 0 else -1`)

**Следствие:** симулятор и предсказатель дают разные результаты для одного и того же сценария.

#### Проблема B: bricks_count из разных источников
- `ball_simulation.py`: `len(game_state.remaining_bricks)` — может быть **stale** (не обновлён после отскока от кирпича)
- `game_loop_physics_paddle.py`: `len(bricks)` — живой список из игрового цикла
- `trajectory_prediction.py`: `len(game_state.remaining_bricks)` — может отличаться от `len(bricks)`

#### Проблема C: bricks_count fallback = 50, но стандартный уровень теперь 5
```python
bricks_count = len(game_state.remaining_bricks) if game_state.remaining_bricks else 50
```
При 0 оставшихся кирпичах симулятор считает, что их 50, и использует `brick_ratio = 0`. Игра использует `if bricks else 1`, что даёт `brick_ratio = 1`.

| Сценарий | Симулятор | Игра |
|---|---|---|
| 0 кирпичей | `brick_ratio=0`, min=2 | `brick_ratio=1`, min=int(speed*0.8)=4 |
| 5 кирпичей | `brick_ratio=0.9`, min=3 | `brick_ratio=0.9`, min=3 |
| 3 кирпича | `brick_ratio=0.94`, min=3 | `brick_ratio=0.94`, min=3 |

Проблема только при 0 кирпичей — но это нештатная ситуация (нет смысла предсказывать траекторию, если не осталось кирпичей).

#### Проблема D: Симулятор не знает о `last_vel_x` и `empty_bounce_tracker`
Игровая физика имеет дополнительную логику после расчёта `min_horizontal_speed`:
```python
# empty_bounce_forcing — нет в симуляторе:
if hasattr(ai_player, "empty_bounce_tracker"):
    empty = ai_player.empty_bounce_tracker.get("consecutive_empty_bounces", 0)
    if empty > 2:
        required_h = min_h + random.randint(3, 6)
        ball.vel_x = direction * required_h

# last_vel_x detection — нет в симуляторе:
if abs(ball._last_vel_x) <= 1 and abs(ball.vel_x) <= 1:
    ball.vel_x = min_horizontal_speed * direction
```
Это означает, что даже при совпадающей формуле `min_horizontal_speed`, фактический `vel_x` после отскока может отличаться из-за дополнительных модификаторов в игровой физике.

---

## 4. Эволюция от `b666472` до HEAD (1c9a418)

### 4.1. Коммит `d4c2549` — "fix: min_horizontal direction in predictor must match game (offset-based, not screen-side-based)"

**Файл:** `ai/trajectory/trajectory_prediction.py`

Исправляет направление в `_calculate_bounce_velocity_x`:
```python
# Было (screen-based):
if bounce_x < self.screen_width // 2:
    new_vel_x = min_horizontal_speed
else:
    new_vel_x = -min_horizontal_speed

# Стало (offset-based):
should_go_right = relative_offset >= 0
new_vel_x = min_horizontal_speed if should_go_right else -min_horizontal_speed
```

**Результат:** `trajectory_prediction.py` теперь синхронизирован с `ball_simulation.py` и `game_loop_physics_paddle.py` по направлению.

---

### 4.2. Коммит `a87ec1c` — "fix: sync paddle position in game_state before trajectory rendering"

**Файл:** `game/game_loop_rendering.py`

**Добавлена синхронизация** позиции платформы перед отрисовкой траектории:
```python
# NEW: перед ai_player.visualize_debug_info(screen)
if (hasattr(ai_player, "current_game_state")
    and ai_player.current_game_state is not None
    and hasattr(ai_player.current_game_state, "paddle_position")):
    ai_player.current_game_state.paddle_position.x = paddle.rect.centerx
```

**Проблема:** `game_state.paddle_position.x` мог быть устаревшим (соответствовал положению платформы на момент последнего обновления AI, а не текущему кадру). Без этой синхронизации предсказание траектории использовало неверную позицию платформы → неверная точка пересечения → неверная отрисовка.

---

### 4.3. Коммит `31f2aab` — "fix: trajectory bounce positions use ball radius offset"

**Файл:** `ai/trajectory/ball_simulation.py`

**Изменение в обработке отскока от стен (`_handle_wall_bounce_x`, `_handle_wall_bounce_y`):**

```python
# Было:
if pos_x <= 0 or pos_x >= screen_width:
    vel_x *= -1
    pos_x = max(0, min(screen_width, pos_x))

# Стало (с учётом радиуса):
min_x = BALL_RADIUS
max_x = screen_width - BALL_RADIUS
if pos_x <= min_x or pos_x >= max_x:
    vel_x *= -1
    pos_x = max(min_x, min(max_x, pos_x))
```

**Аналогично для Y:**
```python
# Было:
if pos_y <= 0:
    vel_y *= -1
    pos_y = max(0, pos_y)

# Стало:
if pos_y <= BALL_RADIUS:
    vel_y *= -1
    pos_y = max(BALL_RADIUS, pos_y)
```

**Проблема:** Без учёта радиуса мяча симулятор считал, что мяч может приблизиться к стене ближе, чем это возможно в реальной игре, что приводило к ошибке в предсказанной траектории (особенно на краях экрана).

---

### 4.4. Коммит `66e8950` — "fix: match green line cutoff to red dot position (paddle_top - radius)"

**Файл:** `ai/ai_player_debug_visualization.py`

Изменение логики разделения pre-bounce / post-bounce траектории: зелёная линия обрезается на уровне верхней кромки платформы + радиус мяча, что соответствует красной точке.

---

### 4.5. Коммиты `958c3b3`, `66f347e`, `0a458a5`, `7c4fe92`, `7f3224e`, `2278207`, `1039d22` — Серия фиксов траектории

Эти коммиты добавляют/убирают:
- Заморозку траектории во время падения мяча к платформе
- Округление ключа кэша
- Обрезание зелёной линии в точке касания платформы
- Логирование offset
- Показ красной точки только когда `vel_y > 0`

**Ключевые изменения (итог):**
1. Кэш был отключён (убрано округление ключа) — траектория теперь пересчитывается каждый кадр
2. Траектория больше не "замораживается" во время падения
3. Зелёная линия обрезается на уровне `paddle.rect.top - BALL_RADIUS`
4. Красная точка показывается только когда мяч летит вниз (`vel_y > 0`)

**Промежуточные правки (создают больше проблем, чем решают):**
- `7c4fe92`: заморозка траектории → убирается в `2278207`
- `7f3224e`: округление ключа кэша до 50px → убирается в `2278207`
- `66f347e`: добавление paddle_x в ключ кэша → становится неактуально при отключении кэша

---

### 4.6. Коммит `1c9a418` (HEAD) — "refactor(physics): consolidate physics modules and improve trajectory prediction"

**Ключевые изменения в этом (последнем) коммите:**

#### `ai/trajectory/ball_simulation.py`
- `_handle_brick_collisions`: добавлена проверка `center_in_brick` для более точного определения факта столкновения с кирпичом

#### `ai/trajectory/trajectory_prediction.py`
- `predict_after_bounce_trajectory`: добавлен опциональный параметр `paddle_center_x` — позволяет передать предсказанную позицию платформы для расчёта пост-отскока
- `MAX_POINTS_AFTER_BOUNCE`: 80 → **2000** (радикальное увеличение количества точек для пост-отскока)
- `MIN_SIMULATION_POINTS`: 500 → **2000** (увеличение количества точек симуляции для гарантированного достижения потолка)

#### `game/game_loop_physics_paddle.py` — Добавлена диагностика траектории
```python
# После отскока: логгирование фактического offset и 5-й точки траектории
_trajectory_logger.warning(
    f"[TRAJECTORY DEBUG] Отскок кадр={frame_counter} | "
    f"факт: offset={actual_offset:.3f} vel=({ball.vel_x},{ball.vel_y}) | "
    f"5-я: ({fifth_above.x:.0f},{fifth_above.y:.0f})"
)
```

#### `ai/ai_player_debug_visualization.py` — Post-bounce с paddle_center_x
```python
# Теперь пост-отскок считается с платформой, отцентрованной на точку приземления:
bounce_pt = GSPoint(intersection.x, paddle_top_y)
post_traj = self.trajectory_predictor.predict_after_bounce_trajectory(
    self.current_game_state, bounce_pt, intersection.x,
    paddle_center_x=intersection.x,  # ← NEW
)
```

#### `game/PyGameBall.py` — Рефакторинг + диагностика
- `_process_physics_and_ai()`: новая функция, вынесена из `main()` для обработки физики и AI
- `_process_user_flag_diagnostic()`: при нажатии Space теперь вычисляет и логирует полную траекторию до и после отскока с 2000 точками
- `_initialize_game_environment()`: инициализация вынесена в отдельную функцию

---

## 5. Файл-by-файл: текущее состояние (HEAD) vs рабочий коммит

### 5.1. `ai/trajectory/ball_simulation.py`

| Параметр | 857d46b (работает) | HEAD (текущий) |
|---|---|---|
| `_handle_paddle_collision` подпись | 7 параметров | 8 параметров (+ `bricks_count`) |
| `min_horizontal_speed` формула | `max(2, speed//2)` | адаптивная: `max(2, int(speed*(0.5+0.3*brick_ratio)))` |
| Направление min_horizontal | screen-based | offset-based |
| `_handle_wall_bounce_x` | без радиуса (0/screen_width) | с радиусом (BALL_RADIUS/screen_width-BALL_RADIUS) |
| `_handle_wall_bounce_y` | без радиуса (0) | с радиусом (BALL_RADIUS) |
| `_handle_brick_collisions` | без center_in_brick | с center_in_brick |

### 5.2. `ai/trajectory/trajectory_prediction.py`

| Параметр | 857d46b (работает) | HEAD (текущий) |
|---|---|---|
| `min_horizontal_speed` формула | `max(2, speed//2)` | адаптивная: зависит от `bricks_count` |
| Направление min_horizontal | screen-based | offset-based |
| `predict_after_bounce` | без `paddle_center_x` | с опциональным `paddle_center_x` |
| `MAX_POINTS_AFTER_BOUNCE` | 80 | 2000 |
| `MIN_SIMULATION_POINTS` | 500 | 2000 |

### 5.3. `game/game_loop_physics_paddle.py`

| Параметр | 857d46b (работает) | HEAD (текущий) |
|---|---|---|
| `min_horizontal_speed` формула | адаптивная | адаптивная (та же) |
| Модульные логгеры | создаются внутри функций | создаются 1 раз на уровне модуля |
| Диагностика траектории | отсутствует | добавлена (логи 5-й точки после отскока) |
| `empty_bounce_tracker` | есть | есть (без изменений) |
| `_frozen_post` cleanup | нет | да (удаляется после отскока) |

### 5.4. `game/game_config.py`

| Параметр | 857d46b | HEAD |
|---|---|---|
| `BRICK_ROWS` | 5 | 1 |
| `BRICK_COLS` | 10 | 5 |
| Всего кирпичей | 50 | 5 |
| `MIN_BRICKS_PER_LEVEL` | 10 | 3 |
| `MAX_BRICKS_PER_LEVEL` | 50 | 5 |

### 5.5. `ai/ai_player_debug_visualization.py`

| Параметр | 857d46b | HEAD |
|---|---|---|
| Post-bounce `paddle_center_x` | нет | `intersection.x` |
| Обрезка "хвоста" | нет | `trajectory[:apex+1]` |

### 5.6. `game/game_loop_rendering.py`

| Параметр | 857d46b | HEAD |
|---|---|---|
| Синхронизация paddle_x перед отрисовкой | нет | да |

### 5.7. `game/game_loop_ai.py`

| Параметр | 857d46b | HEAD |
|---|---|---|
| Pre-bounce diagnostic logging | нет | да |

### 5.8. `game/PyGameBall.py`

| Параметр | 857d46b | HEAD |
|---|---|---|
| Структура `main()` | монолитная | разбита на `_process_physics_and_ai`, `_process_user_flag_diagnostic`, `_initialize_game_environment` |
| User flag (Space) логирование | только базовые параметры | полная диагностика траектории (2000 точек) |

---

## 6. Идентифицированные проблемы (резюме)

### Проблема 1: Расхождение формулы `min_horizontal_speed` между симулятором и игрой
- **Где:** `ball_simulation.py:_handle_paddle_collision` vs `game_loop_physics_paddle.py:handle_paddle_top_bounce`
- **Суть:** При `bricks == 0` симулятор даёт `brick_ratio=0` (fallback 50), игра даёт `brick_ratio=1` (else-ветка). На практике при работе с 5 кирпичами это не проявляется, но при полном очищении уровня — расхождение.

### Проблема 2: Направление `min_horizontal_speed` менялось между коммитами
- **Где:** screen-based vs offset-based
- **Суть:** Коммиты `b666472`, `d4c2549`, `a87ec1c` меняли логику определения направления, создавая периоды рассогласования между симулятором и предсказателем.

### Проблема 3: Игровая физика сложнее симулятора
- **Где:** `game_loop_physics_paddle.py` vs `ball_simulation.py:_handle_paddle_collision`
- **Суть:** Игра содержит `last_vel_x` detection и `empty_bounce_tracker`, которых нет в симуляторе. Даже при идентичной формуле `min_horizontal_speed` итоговый `vel_x` может отличаться.

### Проблема 4: `game_state.paddle_position.x` — stale data
- **Где:** `game_loop_rendering.py` (исправлено в `a87ec1c`)
- **Суть:** game_state содержал позицию платформы на момент последнего вызова AI, а не текущего кадра.

### Проблема 5: Отскок от стен без радиуса мяча
- **Где:** `ball_simulation.py` (исправлено в `31f2aab`)
- **Суть:** Симулятор позволял мячу "заходить" в стены на радиус, что давало неверную траекторию у краёв экрана.

### Проблема 6: Количество точек симуляции
- **Где:** `trajectory_prediction.py`
- **Суть:** `MAX_POINTS_AFTER_BOUNCE` было увеличено с 80 до 2000, `MIN_SIMULATION_POINTS` с 500 до 2000. При текущих 5 кирпичах избыточно, при 50 — оправдано.

### Проблема 7: `game_config.py` — brick count = 5
- **Где:** `game/game_config.py`
- **Суть:** Уменьшение BRICK_ROWS/COLS с 50 до 5 кирпичей — это тестовое изменение для отладки, НЕ финальное. Влияет на `brick_ratio` и, следовательно, на все расчёты `min_horizontal_speed`.

---

## 7. Граф коммитов (траектория-связанные изменения)

```
857d46b ──► b666472 ──► a87ec1c ──► d4c2549 ──► 31f2aab ──► 66e8950 ──► 958c3b3
(работает)   (сломано)   (синх.       (offset-     (радиус      (обрезание    (red dot
                         paddle_x)     based)       стен)        линии)        only if v>0)
             │
             └──► 66f347e ──► 0a458a5 ──► 7c4fe92 ──► 7f3224e ──► 2278207 ──► 1039d22
                  (paddle_x   (обрезание   (заморозка  (кэш 50px)  (без кэша)  (pre-bounce
                  в кэш)      линии)        траектории)                          каждый кадр)
                                                                                  │
                                                                                  ▼
                                                                               1c9a418 (HEAD)
                                                                               (рефакторинг)
```

---

## 8. Корень проблемы

Первоначальная поломка в `b666472` была вызвана попыткой **синхронизировать симулятор траектории с игровой физикой** по формуле `min_horizontal_speed`, но с двумя ошибками:

1. **Разное направление** в симуляторе (offset-based) и предсказателе (screen-based) — в пределах одного коммита
2. **Разные fallback-значения** для `bricks_count` при 0 оставшихся кирпичах

Последующие 16 коммитов пытались исправить симптомы:
- Синхронизация paddle_x (a87ec1c)
- Исправление направления (d4c2549)
- Добавление радиуса стен (31f2aab)
- Эксперименты с кэшем (7f3224e, 2278207)
- Эксперименты с заморозкой траектории (7c4fe92, 2278207, 1039d22)

...но фундаментальная проблема **различий между симуляцией и реальной игровой физикой** остаётся: игра имеет дополнительные модификаторы (empty_bounce_tracker, last_vel_x), которых нет в симуляторе.
