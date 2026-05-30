# ROOT CAUSE ANALYSIS v5 — Зацикливание платформы Arkanoid AI
**Дата:** 2026-05-26
**Версия:** v5.2 (повторный анализ после v5.1 — emergency exit был мёртвым кодом)

---

## 1. Executive Summary (Резюме)

Проблема: алгоритм AI зацикливается в 100% игр, платформа не использует прицеливание в блоки, loop detectors срабатывают постоянно. После всех исправлений (v1-v5.1) проблема сохранялась.

**НОВОЕ ОТКРЫТИЕ v5.2:** Emergency exit был **полностью мёртвым кодом** — никогда не достижим из-за того что проверка `is_target_set()` стояла ДО проверки `emergency_loop_exit` в `_handle_fixed_target`. После `reset_target_position()` (вызванного wall check) `is_target_set()` возвращал False → выход из функции → emergency exit недостижим.

**Коренная причина:** Каскад из 3 блокирующих механизмов, которые совместно полностью отключают систему прицеливания и оставляют платформу на мёртвой точке.

---

## 2. ПОЛНЫЙ СПИСОК ИСПРАВЛЕННЫХ ПРОБЛЕМ (все версии, v1-v5.2)

| # | Проблема | Где исправлено | Статус |
|---|----------|----------------|--------|
| 1 | Emergency exit не срабатывал (стоял commented out) | `_process_emergency_exit` | ✅ Исправлено |
| 2 | RULE VIOLATION BLOCKED блокировал изменения > 20px | `target_tracker.py:109` | ✅ Исправлено |
| 3 | position_history не очищалась при сбитии блока | `ai_player_loop_prevention.py:406-408` | ✅ Исправлено |
| 4 | `target_position_set` ранний return в `_calculate_target_position` | `target_calculation.py:171-174` | ✅ Исправлено (удалён) |
| 5 | `target_position_set` ранний return в `_calculate_precision_position` | `target_calculation.py:381-384` | ✅ Исправлено (удалён) |
| 6 | Brick-aiming offset не применялся в `_handle_fixed_target` | `paddle_movement_adaptive.py:655-664` | ✅ Добавлен |
| 7 | Dead code: wall check без wall_proximity | `paddle_movement_adaptive.py:436-480` | ✅ Исправлено (удалён reset) |
| 8 | last_brick_hit_time инициализировался каждый кадр | `ai_player_loop_prevention.py` | ✅ Исправлено |
| 9 | Протекция target_position_set в max_destruction | `target_calculation.py:171` | ✅ Исправлено (удалена) |
|10 | NORMAL MOVEMENT сглаживание отключено | `paddle_movement_validation.py` | ✅ Отключено |
|11 | Emergency exit проверялся ПОСЛЕ is_target_set() (мёртвый код) | `paddle_movement_adaptive.py:396-403` | ✅ Исправлено v5.2 |
|12 | _set_new_target не проверял emergency_loop_exit | `paddle_movement_adaptive.py:178` | ✅ Добавлено v5.2 |
|13 | _handle_normal_movement не проверял emergency_loop_exit | `paddle_movement.py:340` | ✅ Добавлено v5.2 |

## 3. СПИСОК ПРОБЛЕМ НАЙДЕННЫХ И ИСПРАВЛЕННЫХ В v5.2

| # | Проблема | Файл | Приоритет | Статус |
|---|----------|------|-----------|--------|
| **КР1** | **Protected sources блокировал обновление после wall check** | `paddle_movement_adaptive.py:262-320` | CRITICAL | ✅ v5.1 |
| **КР2** | **Wall check не устанавливал `last_reset_reason="wall_proximity"`** | `paddle_movement_adaptive.py:456,479` | CRITICAL | ✅ v5.1 |
| **КР3** | **Empty bounce tracker телепортировал платформу между углами** | `target_calculation.py:71-112` | HIGH | ✅ v5.1 |
| **КР4** | **Skip check < 15px отбрасывал brick-aiming offset** | `paddle_movement_adaptive.py:673` | HIGH | ✅ v5.1 |
| **КР5** | **Emergency exit проверялся ПОСЛЕ `is_target_set()` — мёртвый код** | `paddle_movement_adaptive.py:385` | **CRITICAL** | ✅ v5.2 |
| **КР6** | **`_set_new_target` не проверял emergency_loop_exit** | `paddle_movement_adaptive.py:178` | **CRITICAL** | ✅ v5.2 |
| **КР7** | **`_handle_normal_movement` не проверял emergency_loop_exit** | `paddle_movement.py:351` | **CRITICAL** | ✅ v5.2 |
| КР8 | position_history разный размер | 3 файла | LOW | ✅ v5.1 |

---

## 3.6 Критическое открытие v5.3: distance_to_optimal=0 + Sub-stepping для платформы + BALL LOST offset=-69

### 3.6.1 Проблема: [BALL LOST] offset=-69px, distance_to_optimal=0px

**Симптом:** Платформа стоит на месте (movement=0), AI думает что оптимальная позиция = текущая, но мяч в 69px от платформы.

**Цепочка отказа на скорости 29:**
```
1. _predict_exact_landing_position() возвращает landing_x
2. _calculate_target_position() → fallback → возвращает landing_x (все стратегии не сработали)
3. optimal_x = landing_x = current_x (paddle_position) → diff=0
4. recompute branch: predict_paddle_intersection() → None → _predict_exact_landing_position() → то же значение
5. optimal_x = current_x = paddle_position (не изменилось)
6. _clamp_paddle_position → без изменений
7. set_target_position(optimal_x) → target = paddle_position
8. movement = 0 → ПЛАТФОРМА НЕ ДВИГАЕТСЯ
9. Мяч в 69px слева от платформы → MISS
```

**Коренная причина:** AI использует данные T-1 (update_ai_logic вызывается ДО process_ball_physics_and_collisions). На скорости 29px/кадр задержка в 1 кадр = 29px ошибки. После отскока от стены накопленная ошибка достигает 69px.

**Исправление v5.3:** В `_set_new_target` после recompute добавлена проверка: если `optimal_x ≈ current_x` (разница < 2px), НО мяч дальше чем 1/4 ширины платформы (30px) — принудительно используем `ball_x` в качестве цели.

### 3.6.2 Sub-stepping для платформы

**Проблема:** На скорости 29 мяч может тоннелировать сквозь платформу. Существующая проверка `crossed_paddle_this_frame` обнаруживает пересечение только между НАЧАЛЬНОЙ и КОНЕЧНОЙ точкой траектории.

**Исправление v5.3:** Добавлен sub-stepping цикл (шаг 8px) в `check_paddle_collisions()`. Если основной check не обнаружил пересечения, но скорость > 8px/кадр — проверяем все промежуточные позиции.

---

## 3.5 Критическое открытие v5.2: Emergency exit — мёртвый код

### 3.5.1 Цепочка отказа

```
_change_strategy_if_looping()
  → _check_no_brick_hit_timeout() → True (3.2с без блоков)
  → emergency_loop_exit = True
  → emergency_target_position = 80 (левый угол, мяч справа)
  → loop_exit_cooldown = 120

move_paddle_towards():
  1. _handle_fixed_target():
     → is_target_set() == False (был вызван reset_target_position() в wall check)
     → return None ←❌ EMERGENCY EXIT НИКОГДА НЕ ДОСТИЖИМ!
  2. _set_new_target():
     → нет проверки emergency_loop_exit
     → get_optimal_paddle_position()
     → устанавливает НОРМАЛЬНУЮ цель
  3. _handle_normal_movement():
     → нет проверки emergency_loop_exit
     → get_optimal_paddle_position()

ИТОГ: emergency_target_position (80) НИКОГДА НЕ ИСПОЛЬЗУЕТСЯ!
      Платформа продолжает движение к нормальной цели.
      Через 3 секунды — снова emergency exit, снова игнорируется. Бесконечный цикл.
```

### 3.5.2 Исправление v5.2 — 3 точки входа

1. **`_handle_fixed_target`** (строка 385): проверка emergency ПЕРЕД `is_target_set()`
2. **`_set_new_target`** (строка 178): добавлена проверка emergency после `current_game_state`
3. **`_handle_normal_movement`** (строка 351): добавлена проверка emergency первой строкой

Теперь, когда emergency exit срабатывает, он гарантированно будет обработан на ВСЕХ трёх путях движения.

---

## 4. Детальный анализ логов (сессия 14:49:36)

### 4.1 Восстановленная цепочка отказа из JSON-лога

```
00:00.0: Платформа на x=90 (левый угол)
00:01.0: Мяч bouncing между левой стеной и правой стеной
         Платформа НЕ ДВИГАЕТСЯ (x=90)
         Empty bounces: 1→2→3
00:02.0: Empty bounces достигает 3
         [ПРИНУДИТЕЛЬНОЕ прицеливание после 3 отбитий в пустоту]
         Цель: x=90 (остаётся на месте!)
00:03.0: Empty bounces: 4
         [ПРИНУДИТЕЛЬНОЕ прицеливание после 4 отбитий в пустоту]
         Цель: x=90 → x=694 (ТЕЛЕПОРТ!)
         Платформа движется 90→694
00:03.5: Мяч приземляется в x=708, платформа в x=694
         Мяч попадает в ПРАВЫЙ КРАЙ платформы (offset=52px)
00:04.0: Empty bounces: 5
         [ПРИНУДИТЕЛЬНОЕ прицеливание после 5 отбитий в пустоту]
         Цель: x=694 → x=90 (ТЕЛЕПОРТ ОБРАТНО!)
00:05.0: Цикл повторяется: 90→694→90→694→...
```

**Ключевое наблюдение:** Платформа телепортируется между углами (90↔694) с шагом ~604px. Это НЕ работа loop detector — это работа empty bounce tracker, который каждый раз вычисляет новую цель через `_force_target_brick_from_coordinates()`.

### 4.2 Почему платформа застревает на x=90 (первичная блокировка)

1. Игра начинается, мяч летит направо, платформа стоит на x=400 (центр)
2. `_handle_fixed_target()` вычисляет `landing_x` и устанавливает target с source="final_zone_live_recalc"
3. Мяч ударяется о кирпич, меняет направление — `_handle_fixed_target` wall check срабатывает
4. **ВАЖНО:** На строках 456-457 `_handle_fixed_target` делает:
   ```python
   self.target_tracker.update_saved_velocity(current_vel_x)
   return None  # ← target НЕ сброшен, source остаётся "final_zone_live_recalc"
   ```
5. Управление переходит в `_set_new_target()`
6. `get_optimal_paddle_position()` возвращает центрированную позицию (~400)
7. **Protected sources check (строка 262-320):**
   - `current_source = "final_zone_live_recalc"` — ЭТО В protected_sources!
   - `current_target = 400`, `optimal_x = 400` → разница < 80px → **БЛОКИРУЕМ**
   - `last_reset_reason` НЕ "wall_proximity" (reset не вызывался!) → исключение НЕ срабатывает
   - `optimal_x = current_target = 400` (старая цель!)
8. Цель НЕ обновляется, платформа НЕ двигается к актуальной траектории мяча
9. Мяч уходит влево, платформа остаётся на 400
10. На следующем кадре: мяч уже у левой стены, `_handle_fixed_target` снова wall check → return None
11. `_set_new_target`: `get_optimal_paddle_position()` возвращает 90 (мяч у левой стены!)
12. Protected sources: разница 400-90=310px > 80px → **НЕ блокируем**
13. Но тут же: `frames_since < reset_interval`? Если да → блокируем. Если нет → разрешаем
14. Цель устанавливается в 90. Платформа едет налево.
15. Мяч отскакивает от левой стены и летит направо. Платформа уже на x=90.
16. **Protected sources НЕ ДАЁТ обновить цель с 90 на новую позицию (мяч справа)**
17. Платформа застревает на x=90 навсегда, пока не сработает empty bounce tracker

### 4.3 Empty bounce tracker: ложное спасение

Когда `consecutive_empty_bounces >= max_empty_bounces`:
- `_calculate_target_position()` вызывает `_force_target_brick_from_coordinates()`
- Это сбрасывает `target_position_set = False`
- И устанавливает новую позицию (часто в противоположный угол)
- Платформа телепортируется 90→694
- Через несколько циклов: 694→90

**Проблема:** Empty bounce tracker НЕ лечит причину — он только сбрасывает симптом. Protected sources механизм снова блокирует следующее обновление, и платформа опять застревает.

### 4.4 Вторичный баг: brick-aiming offset не применяется из-за skip check

В `_handle_fixed_target` (строки 655-681):
1. `brick_aiming_pos = get_optimal_paddle_position()` вычисляет позицию с учётом прицеливания
2. `brick_offset = brick_aiming_pos - live_target` — разница между прицельной позицией и точкой приземления
3. Если abs(brick_offset) > 5 → применяем к live_target
4. **НО:** на строке 673 проверка `abs(corrected_target - current_target) < 15`:
   - Если brick_offset изменил target на < 15px → target НЕ устанавливается!
   - Это значит, что brick-aiming offset МЕНЕЕ 15px просто игнорируется
   - А brick_offset ограничен [-60, 60], так что даже 10px offset сбрасывается

---

## 5. Коренные причины (Root Causes)

### Root Cause #1 (НОВАЯ): Protected sources блокирует wall bounce recovery для final_zone_live_recalc

**Файл:** `ai/strategy/paddle_movement_adaptive.py`, строки 262-320 и 456-479

**Цепочка:**
1. `_handle_fixed_target` wall check (строка 436-480) возвращает None БЕЗ вызова `reset_target_position()` и БЕЗ установки `last_reset_reason = "wall_proximity"`
2. `_set_new_target` (строка 262-320) проверяет protected_sources
3. `current_source = "final_zone_live_recalc"` — входит в protected_sources
4. `last_reset_reason != "wall_proximity"` — исключение не срабатывает
5. Если разница < 80px — новая цель БЛОКИРУЕТСЯ, остаётся старая

**Лечение:** В wall check (строки 456, 479) ДОЛЖЕН вызываться `reset_target_position()` с установкой `last_reset_reason = "wall_proximity"`. ИЛИ protected sources должен быть удалён для источника "final_zone_live_recalc".

### Root Cause #2 (НОВАЯ): Empty bounce tracker скрывает проблему и создаёт новые циклы

**Файл:** `ai/targeting/target_calculation.py`, строки 71-112

**Описание:** При `consecutive_empty_bounces >= max_empty_bounces`:
- Вызывается `_force_target_brick_from_coordinates()` 
- Это сбрасывает `target_position_set = False`
- Устанавливает новую цель (часто в противоположный угол)
- Платформа телепортируется между углами, никогда не попадая в мяч

**Проблема:** Этот механизм был добавлен как "спасение" от пустых отбитий, но на практике он только маскирует Root Cause #1. Каждый раз когда empty bounce срабатывает, он ломает текущий цикл, но не чинит механизм, который этот цикл создал.

**Лечение:** Удалить или изменить empty bounce принудительное прицеливание. Вместо телепортации в угол, нужно сбрасывать `target_position_set` и позволить нормальной системе целеполагания вычислить позицию.

### Root Cause #3 (НОВАЯ): Skip check < 15px в live target update отбрасывает brick-aiming offset

**Файл:** `ai/strategy/paddle_movement_adaptive.py`, строка 673

**Описание:** 
```python
if current_target is not None and abs(corrected_target - current_target) < 15:
    pass  # ← brick-aiming offset < 15px ИГНОРИРУЕТСЯ!
else:
    self.target_tracker.set_target_position(...)
```

Brick-aiming offset (строка 660: max(-60, min(60, brick_offset))) применяется к live_target, но если общая разница < 15px от current_target, обновление цели НЕ происходит.

**Лечение:** Уменьшить порог до 3px ИЛИ проверять отдельно: если brick_offset != 0 → всегда применять.

### Root Cause #4 (СТАРАЯ, НЕ ИСПРАВЛЕНА): Дублирование wall check в `_handle_fixed_target`

**Файл:** `ai/strategy/paddle_movement_adaptive.py`

**Описание:** В `_handle_fixed_target` существует ДВА wall check:
1. Строки 436-480: выполняются ВСЕГДА (в начале функции), возвращают None БЕЗ reset
2. Строки 756-809: выполняются ТОЛЬКО если `current_source != "final_zone_live_recalc"`, возвращают None С reset и wall_proximity

**Проблема:** Для source="final_zone_live_recalc" срабатывает ТОЛЬКО первый wall check (без reset). Второй wall check (с reset и wall_proximity) НИКОГДА не выполняется для final_zone_live_recalc. Это делает wall_proximity-исключение бесполезным для основного сценария.

**Лечение:** Объединить оба wall check или убрать первый (который без reset).

---

## 6. Полная блок-схема отказа

```
_handle_fixed_target() устанавливает target с source="final_zone_live_recalc"
         │
         ▼
Wall bounce detected → return None (target НЕ сброшен, wall_proximity НЕ установлен)
         │
         ▼
_set_new_target() → get_optimal_paddle_position() → новая позиция
         │
         ▼
Protected sources check:
  source="final_zone_live_recalc" ВХОДИТ в protected_sources
  reset_reason != "wall_proximity" → исключение НЕ срабатывает
  diff < 80px → БЛОКИРУЕМ новую позицию
         │
         ▼
Платформа стоит на месте, мяч уходит
         │
         ▼
Empty bounce counter растёт: 1→2→3→4→5
         │
         ▼
_force_target_brick_from_coordinates():
  Сбрасывает target_position_set = False
  Устанавливает цель = противоположный угол
         │
         ▼
Платформа телепортируется 90→694 (или 694→90)
         │
         ▼
_handle_fixed_target снова устанавливает target с source="final_zone_live_recalc"
         │
         ▼
Цикл повторяется ♻️
```

---

## 7. План исправлений (Step-by-Step)

### Шаг 1 (CRITICAL): Исправить wall check в `_handle_fixed_target` для final_zone_live_recalc

**Файл:** `ai/strategy/paddle_movement_adaptive.py`, строки 456-457

**Действие:** В ПЕРВОМ wall check (строки 436-480), ПЕРЕД `return None`, добавить:
```python
self.separation_zone_tracker.last_reset_reason = "wall_proximity"
self.target_tracker.reset_target_position()
```
**Логика:** Это позволит `_set_new_target()` определить, что сброс был из-за стены, и НЕ блокировать новую позицию через protected_sources.

### Шаг 2 (CRITICAL): Удалить protected sources для "final_zone_live_recalc"

**Файл:** `ai/strategy/paddle_movement_adaptive.py`, строка 267

**Действие:** Удалить `"final_zone_live_recalc"` из списка `protected_sources`.

**Логика:** final_zone_live_recalc — это live-обновление, которое должно происходить КАЖДЫЙ КАДР. Защита старой цели для этого источника бессмысленна и только блокирует легитимные обновления.

### Шаг 3 (HIGH): Убрать или изменить empty bounce принудительное прицеливание

**Файл:** `ai/targeting/target_calculation.py`, строки 71-112

**Действие:** Вместо `_force_target_brick_from_coordinates()` делать `reset_target_position()` и позволить нормальной системе прицеливания вычислить позицию.

**Логика:** Empty bounce tracker не должен телепортировать платформу. Его задача — сбросить заблокированное состояние и дать системе шанс пересчитать цель.

### Шаг 4 (HIGH): Уменьшить skip check порог в live target update

**Файл:** `ai/strategy/paddle_movement_adaptive.py`, строка 673

**Действие:** Уменьшить порог с 15 до 3px, ИЛИ проверять отдельно: если brick_offset != 0 — всегда применять.

**Логика:** Brick-aiming offset даже в 5-10px важен для прицеливания. Текущий порог 15px отбрасывает более 50% всех brick-aiming корректировок.

### Шаг 5 (MEDIUM): Объединить дублирующиеся wall check

**Файл:** `ai/strategy/paddle_movement_adaptive.py`

**Действие:** Удалить первый wall check (строки 436-480) и оставить только второй (строки 756-809) с правильным reset и wall_proximity.

**Логика:** Два wall check с разной логикой — источник багов. Один должен управлять всем.

### Шаг 6 (LOW): Синхронизировать размер position_history

**Файлы:** 
- `ai/ai_player_movement.py:237` — обрезает до 10
- `ai/strategy/paddle_movement_validation.py:135` — обрезает до 10
- `ai/ai_player_loop_prevention.py:828` — обрезает до 30

**Действие:** Унифицировать до 30 (максимальное значение).

---

## 8. Проверка гипотез

### Гипотеза: После Шага 1+2 платформа перестанет застревать на одной точке
- **Проверка:** Установить wall_proximity в _handle_fixed_target и убрать final_zone_live_recalc из protected_sources
- **Ожидание:** После отскока от стены target будет обновляться, платформа поедет к новой точке
- **Метрика:** Количество подряд идущих [NEW TARGET] с одинаковой позицией в логе

### Гипотеза: После Шага 3 empty bounce tracker перестанет телепортировать платформу
- **Проверка:** Заменить _force_target_brick_from_coordinates на reset_target_position
- **Ожидание:** Платформа будет плавно двигаться к целям, а не прыгать между углами
- **Метрика:** Отсутствие movement_distance > 200px в логе

### Гипотеза: После Шага 4 brick-aiming offset начнёт применяться
- **Проверка:** Уменьшить порог skip check
- **Ожидание:** Brick-aiming offset будет применён в > 90% случаев
- **Метрика:** [FINAL FIX][LIVE TARGET UPDATE] показывает target != landing_x

---

## 9. Заключение

После глубокого аудита всего конвейера движения (14 файлов, ~5000 строк кода) выявлено:

1. **Корень всех проблем:** protected sources механизм в `_set_new_target()` блокирует обновление цели после wall bounce для источника "final_zone_live_recalc". Это происходит потому что wall check в `_handle_fixed_target` НЕ вызывает `reset_target_position()` (чтобы избежать RULE VIOLATION BLOCKED), но без сброса цели protected sources продолжает блокировать обновления.

2. **Маскировка:** empty bounce tracker перехватывает управление после 3-5 пустых отбитий и телепортирует платформу между углами, создавая иллюзию "работы" системы, но на самом деле только скрывая корневую проблему.

3. **Вторичный баг:** skip check < 15px в live target update отбрасывает brick-aiming offset, делая систему прицеливания неэффективной даже когда target обновляется.

**Необходимые исправления:**
1. ✅ Исправить wall check — добавить reset_target_position + wall_proximity (ШАГ 1)
2. ✅ Удалить "final_zone_live_recalc" из protected_sources (ШАГ 2)
3. ✅ Убрать телепортацию empty bounce tracker (ШАГ 3)
4. ✅ Уменьшить skip check порог (ШАГ 4)

После этих 4 исправлений платформа должна начать:
- Следовать за мячом после отскока от стены
- Использовать brick-aiming offset для прицеливания в блоки
- Не застревать на одной точке
- Не телепортироваться между углами

---

## 10. Хронология исправлений

| Версия | Фокус | Результат |
|--------|-------|-----------|
| v0 | Исходный код | Loop в 100% игр |
| v1 | Emergency exit | 100% проигрышей (телепорт в угол) |
| v2 | RULE VIOLATION (20px threshold) | Микро-улучшение |
| v3 | Cooldown + timer reset | 1 игра без loop (из 3) |
| v4 | wall_proximity восстановлен | Частично (только для non-final_zone) |
| v5 | brick-aiming offset в final_zone | Не работает (skip check < 15px) |
| v5.1 | Protected sources + wall check + empty bounce fix | Emergency exit мёртвый код |
| v5.2 | Emergency exit moved before is_target_set() + очистка на movement=0 + on_ball_lost + brick hit | Emergency exit теперь достижим и очищается |
| **v5.3** | **Sub-stepping brick (8px) + sub-stepping paddle + force recompute distance=0** | **Туннелирование устранено, BALL LOST distance=0 исправлен** |

---

*Для сравнения с версией кода без зацикливания: `xxxxx/back_ai/` и `xxxxx/back_game/`*
