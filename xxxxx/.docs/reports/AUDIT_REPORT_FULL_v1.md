# АУДИТ ПРОЕКТА Arkanoid AI — КОНСОЛИДИРОВАННЫЙ ОТЧЁТ v2
**Дата:** 2026-05-26  
**Всего проанализировано:** ~90 Python-файлов, ~15000 строк кода, 3 JSON-сессии (19K+36K+5K записей), 12 лог-файлов, settings.json

---

## ТАБЛИЦА СТАТУСА ЗАДАЧ

| # | Краткое название | Приоритет | Статус | Исправлено в |
|---|-----------------|-----------|--------|-------------|
| КР1 | Buffer zone — остановка при ненулевом движении | CRITICAL | ✅ Исправлено | `paddle_movement_adaptive.py:931-1000` |
| КР2 | Dead code: `return` перед дубликатом (адаптив) | CRITICAL | ✅ Исправлено | `paddle_movement_adaptive.py:381-384` |
| КР3 | Dead code: `return` перед дубликатом (валидация) | CRITICAL | ✅ Исправлено | `paddle_movement_validation.py:108-113` |
| КР4 | `_update_loop_tracking` триплицирован | CRITICAL | ✅ Исправлено | `ai_player_movement.py:223-250`, `paddle_movement_validation.py:115-142` |
| КР5 | `learning_system = None` — 25 dead code блоков | CRITICAL | ✅ Исправлено | `ai_player.py:148-150` + `_NullLearningSystem` stub |
| КР6 | `ball_speed` без присваивания | CRITICAL | ✅ Исправлено | `paddle_movement.py:420` |
| КР7 | `final_zone_live_recalc` на каждом кадре для всех расстояний | **CRITICAL** | ✅ Исправлено | `paddle_movement_adaptive.py:618-710` |
| КР8 | Мёртвые константы buffer zone удалены | CRITICAL | ✅ Исправлено | `paddle_movement_adaptive.py:15-22` |
| КР9 | Emergency exit — ложное срабатывание таймера (3с → 8с) | **CRITICAL** | ✅ Исправлено | `ai_player_loop_prevention.py:45-46` |
| КР10 | Emergency exit не проверяет cooldown перед срабатыванием | **CRITICAL** | ✅ Исправлено | `ai_player_loop_prevention.py:562-565` |
| ВЫ1 | `reset_target_position` молча игнорируется | HIGH | ❌ Не исправлено | — |
| ВЫ2 | `_detect_loop_pattern` вызывается дважды | HIGH | ❌ Не исправлено | — |
| ВЫ3 | T-1 задержка AI (update ДО physics) | HIGH | ❌ Не исправлено | — |
| ВЫ4 | Пропуск расчётов 50-67% кадров | HIGH | ❌ Не исправлено | — |
| СР1 | `last_reset_reason` не сбрасывается | MEDIUM | ❌ Не исправлено | — |
| СР2 | `max_empty_bounces=1` агрессивно | MEDIUM | ❌ Не исправлено | — |
| СР3 | Все 8 детекторов зацикливания включены | MEDIUM | ❌ Не исправлено | — |
| СР4 | `ball_speed` fallback=25 vs real=28 | MEDIUM | ❌ Не исправлено | — |
| НЗ1 | Дублирующийся wall check | LOW | ❌ Не исправлено | — |
| НЗ2 | `_detect_corridors` при <3 блоков | LOW | ❌ Не исправлено | — |
| НЗ3 | try/except импорты в PyGameBall | LOW | ❌ Не исправлено | — |
| НЗ4 | `loop_detection_counter` не инкрементится | LOW | ❌ Не исправлено | — |

---

## 🔴 CRITICAL (Блокирующие дефекты)

### КР1. Buffer-zone — остановка при ненулевом движении ✅ ИСПРАВЛЕНО
**Файл:** `ai/strategy/paddle_movement_adaptive.py:963-1028`  
**Статус:** ✅ Буферная зона полностью удалена. Платформа ВСЕГДА движется к цели при `distance > tolerance`.  

**Было:** трёхветочная логика `if d > tolerance+buffer → move / elif d <= tolerance → stop / else → stop`.  
**Стало:** двухветочная `if d <= tolerance → check & stop / else → ALWAYS move`.  

---

### КР2. Dead code в `_set_new_target` ✅ ИСПРАВЛЕНО
**Файл:** `ai/strategy/paddle_movement_adaptive.py:381-384` — удалён дублирующий код после `return`.

---

### КР3. Dead code в `_calculate_smooth_movement` ✅ ИСПРАВЛЕНО
**Файл:** `ai/strategy/paddle_movement_validation.py:108-113` — удалён дубликат блока return.

---

### КР4. `_update_loop_tracking` триплицирован ✅ ИСПРАВЛЕНО
**Файлы:**  
- Удалён: `ai/ai_player_movement.py:223-250`  
- Удалён: `ai/strategy/paddle_movement_validation.py:115-142`  
- Оставлен: `ai/ai_player_loop_prevention.py:793-837` — каноническая версия с именованными константами (`LOOP_POSITION_HISTORY_SIZE`, `LOOP_TRAJECTORY_HISTORY_SIZE`)

**Проблема:** Три реализации с разной логикой усечения:  
- `AIPlayerMovementMixin`: movement=20, position=30, **trajectory=10→[-5:]** (теряет 5 элементов!)  
- `PaddleMovementValidationMixin`: movement=**10→[-20:]** (усекает до 10, хранит 20 — баг!)  
- `AIPlayerLoopPreventionMixin`: movement=20, position=30, trajectory=20 — **единственно корректная**

MRO-конфликт: при вызове из `PaddleMovementStrategy` побеждала `PaddleMovementValidationMixin` (с баговой 10→20). При вызове из `AIPlayer` побеждала `AIPlayerMovementMixin`.

---

### КР5. `learning_system = None` — 25 dead code блоков ✅ ИСПРАВЛЕНО
**Файл:** `ai/ai_player.py:148-150`  
**Суть:** `self.learning_system = None` заменён на `self.learning_system = _NullLearningSystem()`.  
**Заглушка (`_NullLearningSystem`)** реализует 4 метода:
- `apply_user_prompt_rules()` → `{}`
- `get_strategy_recommendation()` → `{}`  
- `predict_success_probability()` → `1.0` (всегда разрешать)
- `get_optimal_position_preference()` → `0.5` (нейтрально)

Все 25+ блоков `if self.learning_system is not None:` теперь проходят (заглушка не None) и возвращают корректные значения по умолчанию. Больше никакого мёртвого кода.

---

### КР6. `ball_speed` без присваивания ✅ ИСПРАВЛЕНО
**Файл:** `ai/strategy/paddle_movement.py:420`. Удалён.

---

### КР7. `final_zone_live_recalc` на каждом кадре для всех расстояний ✅ ИСПРАВЛЕНО
**Файл:** `ai/strategy/paddle_movement_adaptive.py:618-710`  
**Лог-доказательство:** Сессия `20260526_162433_873.json` — все 103 движения типа `moving_to_fixed_target`, зацикливание между 500↔522 (осцилляция 8-10px).

**Механизм отказа (вторичный, после исправления КР1):**
1. Live target пересчитывается на КАЖДОМ кадре для ВСЕХ расстояний
2. Симуляция полёта мяча (float-математика с `time_to_paddle`) даёт разные результаты каждый кадр из-за округлений
3. Порог обновления 3px слишком мал — target меняется почти каждый кадр
4. Платформа гоняется за постоянно меняющейся целью → осцилляция 500↔522

**Исправление:**
- Live target обновляется ТОЛЬКО когда `in_final_intercept_zone=True` (< 140px от платформы) ИЛИ изменение > 15px
- Порог обновления повышен с 3px до 15px для общего случая
- Мёртвые константы buffer zone удалены (КР8)

---

### КР8. Мёртвые константы buffer zone ✅ ИСПРАВЛЕНО
Удалены: `TIME_STOP_THRESHOLD`, `TIME_BUFFER_IGNORE`, `BUFFER_MULTIPLIER_CRITICAL`, `BUFFER_MULTIPLIER_SPEED_28`, `BUFFER_MULTIPLIER_SPEED_25`, `BUFFER_MULTIPLIER_SPEED_20`, `BUFFER_MULTIPLIER_DEFAULT`.

---

### КР9. Emergency loop exit — ложное срабатывание таймера безопасности (3с) ✅ ИСПРАВЛЕНО
**Файл:** `ai/ai_player_loop_prevention.py:451-452`  
**Лог-доказательство:** Сессия `16:39-37`, line 4637-4640.

**Механизм отказа:**
1. `adaptive_timeout = max(3.0, min(15.0, 60/ball_vel_y))` при `ball_vel_y=29` → 2.07 → clamped to 3.0с
2. Таймер срабатывает через 3 секунды без сбитых блоков
3. Однако ball_speed=29 → полёт от платформы до потолка ≈ 0.3с → 10 циклов за 3с
4. Если за 10 циклов мяч ни разу не задел блок (например, летит по коридору) — это НЕ зацикливание, а ошибка прицеливания
5. Emergency exit отправляет платформу в угол (x=80), хотя она уже у левого края (x=91) — движения на 11px, промаха не происходит

**Исправление:**
- `LOOP_NO_BRICK_HIT_MIN_TIMEOUT_SEC` увеличен с **3.0 до 8.0** (≈24 цикла на ball_speed=29)
- `LOOP_NO_BRICK_HIT_MAX_TIMEOUT_SEC` увеличен с **15.0 до 20.0**
- Emergency exit срабатывает ТОЛЬКО при `loop_exit_cooldown <= 0` (не чаще 1 раза в 5 секунд)

---

### КР10. Emergency exit не проверяет cooldown перед срабатыванием ✅ ИСПРАВЛЕНО
**Файл:** `ai/ai_player_loop_prevention.py:562-565`

**Механизм отказа:** Emergency exit срабатывал каждые 3 секунды повторно, так как `strategy_change_cooldown` сбрасывался в 120, но проверка `cooldown_active` стояла ПОСЛЕ блока emergency exit (line 604). Emergency exit возвращался по `return` на line 602, не доходя до проверки.

**Исправление:** Добавлена проверка `loop_exit_cooldown > 0` ДО входа в emergency exit. Cooldown увеличен с 120 (2с) до 300 (5с).

---

## 🟠 HIGH (Существенные дефекты)

### ВЫ1. `reset_target_position()` в `target_tracker.py:170-176` может молча игнорировать сброс

**Файл:** `ai/strategy/target_tracker.py:170-176`
```python
if hasattr(self.separation_zone_tracker, "target_reset_frame"):
    ms_since_last_reset = current_frame - self.separation_zone_tracker.target_reset_frame
    if ms_since_last_reset < self.separation_zone_tracker.MIN_RESET_INTERVAL:
        return  # ← МОЛЧАЛИВЫЙ ИГНОР БЕЗ ЛОГИРОВАНИЯ!
```

Когда код вызывает `reset_target_position()` после wall bounce, reset может быть проигнорирован если прошло <150ms. При этом:
- `_handle_fixed_target` возвращает None (после wall check)
- `_set_new_target` проверяет `is_target_set()` — True (reset не сработал!)
- `_set_new_target` не может установить новую цель
- Платформа застревает

**Путь решения:** Добавить логирование при игнорировании reset. Уменьшить `MIN_RESET_INTERVAL` до 50ms или убрать защиту.

---

### ВЫ2. `_change_strategy_if_looping` вызывает `_detect_loop_pattern` дважды за вызов

**Файл:** `ai/ai_player_loop_prevention.py:543-551`
```python
def _change_strategy_if_looping(self) -> None:
    if not self._detect_loop_pattern():  # ← ПЕРВЫЙ ВЫЗОВ
        return
    if self._check_no_brick_hit_timeout() and ...:  # ← ВТОРОЙ (через _detect_loop_pattern не вызывается)
```

`_detect_loop_pattern()` в строке 627-629:
```python
for key in list(self.loop_prevention_system.keys()):
    if key.endswith("_detected"):
        self.loop_prevention_system[key] = False
```
Этот цикл **сбрасывает флаги всех детекторов**, включая `_no_brick_timeout_detected`.

**Путь решения:** Убрать цикл очистки флагов из `_change_strategy_if_looping`.

---

### ВЫ3. `update_ai_logic` вызывается ДО `process_ball_physics_and_collisions`

**Файл:** `game/PyGameBall.py:496-508` (update_ai_logic) vs `game/PyGameBall.py:527-542` (process_ball_physics_and_collisions)

AI видит мяч **на позиции T-1**. На скорости 28px/кадр задержка в 1 кадр = 28px ошибки.

**Путь решения:** Перенести `update_ai_logic` ПОСЛЕ `process_ball_physics_and_collisions`.

---

### ВЫ4. `_should_skip_calculation` пропускает расчёты в 50-67% кадров

**Файл:** `ai/ai_player_state.py:177-222`

**Путь решения:** Отключить адаптивное пропускание расчётов при `ball_speed > 20`.

---

## 🟡 MEDIUM (Значимые дефекты)

### СР1. `last_reset_reason` устанавливается только в `wall_proximity` — не сбрасывается

**Файл:** `ai/strategy/paddle_movement_adaptive.py`
Устанавливается в строках 478, 501, 804, 829. **НИГДЕ** не сбрасывается обратно в `None`.

**Путь решения:** Сбрасывать `last_reset_reason = None` в `reset_target_position()`.

---

### СР2. `max_empty_bounces = 1` — пустые отбития не допускаются

**Файл:** `ai/ai_player.py:287` — `"max_empty_bounces": 1`

**Путь решения:** Установить `max_empty_bounces = 3`.

---

### СР3. Все 8 детекторов зацикливания включены — создают шум, не решая проблему

**Файл:** `game/settings.json` — все `true`

**Путь решения:** Исправить КР1, затем отключить/удалить избыточные детекторы.

---

### СР4. Противоречие: `ball_speed=28` в settings.json, но `initial_ball_speed=25` в fallback

**Файл:** `ai/ai_player.py:271` — `initial_ball_speed = 25`
**Файл:** `game/settings.json:3` — `"ball_speed": 28`

**Путь решения:** Синхронизировать значения.

---

## 🟢 LOW (Малозначимые дефекты)

### НЗ1. Дублирующийся wall check в `_handle_fixed_target`

**Файл:** `ai/strategy/paddle_movement_adaptive.py:459-504` и `:781-832`

---

### НЗ2. `_detect_corridors` требует `len(bricks) < 3` для early return

**Файл:** `ai/targeting/targeting_calculation.py:230`

---

### НЗ3. Импорты с try/except в `PyGameBall.py` — скрывают ошибки

**Файл:** `game/PyGameBall.py:79-162`

---

### НЗ4. `game_state.container.AIState.loop_detection_counter` никогда не инкрементится

**Файл:** `game/game_state_container.py:54`

---

## 📊 ИТОГОВАЯ ПРИОРИТИЗАЦИЯ

| # | Дефект | Файл:строка | Тип | Приоритет |
|---|--------|-------------|-----|-----------|
| 1 | Buffer zone > distance → остановка при ненулевом движении | `paddle_movement_adaptive.py:963-1028` | Логика | **CRITICAL** |
| 2 | Dead code: return перед дубликатом | `paddle_movement_adaptive.py:381-384` | Мёртвый код | CRITICAL |
| 3 | Dead code: return перед дубликатом | `paddle_movement_validation.py:100-113` | Мёртвый код | CRITICAL |
| 4 | `_update_loop_tracking` триплицирован | 3 файла | Дублирование | CRITICAL |
| 5 | `learning_system = None` → 25 dead code blocks | 5 файлов | Мёртвый код | CRITICAL |
| 6 | `ball_speed` без присваивания | `paddle_movement.py:420` | Мёртвый код | CRITICAL |
| 7 | `reset_target_position` молча игнорируется | `target_tracker.py:170-176` | Логика | **HIGH** |
| 8 | `_detect_loop_pattern` вызывается дважды | `ai_player_loop_prevention.py:543-619` | Логика | HIGH |
| 9 | T-1 задержка AI (update ДО physics) | `PyGameBall.py:496 vs 527` | Архитектура | HIGH |
| 10 | Пропуск расчётов 50-67% кадров | `ai_player_state.py:177-222` | Производительность | HIGH |
| 11 | `last_reset_reason` не сбрасывается | `paddle_movement_adaptive.py` | Логика | MEDIUM |
| 12 | `max_empty_bounces=1` агрессивно | `ai_player.py:287` | Настройка | MEDIUM |
| 13 | Все 8 детекторов зацикливания включены | `settings.json` | Настройка | MEDIUM |
| 14 | `ball_speed` fallback=25 vs real=28 | `ai_player.py:271` | Настройка | MEDIUM |
| 15 | Дублирующийся wall check | `paddle_movement_adaptive.py:459,781` | Дублирование | LOW |
| 16 | `_detect_corridors` при <3 блоков | `targeting_calculation.py:230` | Производительность | LOW |
| 17 | try/except импорты в PyGameBall | `PyGameBall.py:79-162` | Архитектура | LOW |

---

## 💡 ГИПОТЕЗЫ ПОВЕДЕНИЯ

| # | Гипотеза | Статус |
|---|----------|--------|
| H1 | Платформа зависает НЕ из-за loop detector, а из-за buffer zone при movement=0 когда нужно движение в другую сторону | ✅ ПОДТВЕРЖДЕНО логами |
| H2 | `reset_target_position` молча игнорируется через `MIN_RESET_INTERVAL`, оставляя `is_target_set=True` | ✅ ПОДТВЕРЖДЕНО кодом |
| H3 | Emergency exit срабатывает, платформа едет в угол, но НЕ возвращается (флаг очищается при movement=0) | ✅ ПОДТВЕРЖДЕНО кодом |

---

## 🛠 ПЛАН ИСПРАВЛЕНИЙ (3 шага)

### Шаг 1 (CRITICAL): Убрать buffer_zone
В `_handle_fixed_target`, lines 963-1028, изменить логику: если `distance_to_target > 3px` → **двигаться к цели** независимо от buffer_zone. Убрать условие "в буферной зоне, останавливаемся".

### Шаг 2 (CRITICAL): Убрать блокировку reset_target_position
Убрать `MIN_RESET_INTERVAL` guard из `reset_target_position()` или уменьшить до 20ms.

### Шаг 3 (HIGH): Исправить T-1 задержку
Перенести `update_ai_logic` ПОСЛЕ `process_ball_physics_and_collisions`.
